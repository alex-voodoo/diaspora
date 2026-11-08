"""
Admin utilities
"""

import io
import logging
import os.path
import pathlib
import re
import shutil
from collections.abc import Callable

from telegram import BotCommand, InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import Application, CallbackQueryHandler, CommandHandler, ContextTypes, ConversationHandler, \
    MessageHandler, filters

from . import i18n
from .bot import reply, send
from .checks import is_admin
from .messaging_helpers import safe_delete_message, talking_private
from .settings import settings

_COMMAND_ADMIN = "admin"
_COMMAND_ADMIN_CANCEL = "admin-cancel"
_QUERY_ADMIN_FEATURE_FORMAT = "admin-feature:{index}"
_QUERY_ADMIN_FEATURE_RE = re.compile("^admin-feature:(\\d+)$")
_COMMAND_ADMIN_FEATURE_CANCEL = "admin_feature-cancel"

_ADMIN_UPLOADING = 1

feature_commands = None

_feature_admin_handlers = []


class FeatureAdminFileHandler:
    """Helper class for features that need to import and export files.
    """

    def __init__(self, filename: str, file_mime_type: str, query_main_menu: str, feature_prefix: str, file_suffix: str=None):
        self._filename = filename
        self._file_mime_type = file_mime_type

        self._query_main_menu = query_main_menu
        self._query_download = f"{feature_prefix}-admin-download-{file_suffix or "file"}"
        self._query_upload = f"{feature_prefix}-admin-upload-{file_suffix or "file"}"
        self._query_upload_cancel = f"{feature_prefix}-admin-upload-{file_suffix or "file"}-cancel"

        trans = i18n.default()
        self._download_button_title = trans.gettext("GENERIC_BUTTON_DOWNLOAD")
        self._upload_button_title = trans.gettext("GENERIC_BUTTON_UPLOAD")
        self._upload_cancel_button_title = trans.gettext("GENERIC_BUTTON_CANCEL")

        self._message_file_sent = trans.gettext("GENERIC_MESSAGE_FILE_SENT")
        self._message_awaiting_file = trans.gettext("GENERIC_MESSAGE_AWAITING_FILE")
        self._message_file_accepted = trans.gettext("GENERIC_MESSAGE_FILE_UPLOAD_ACCEPTED")
        self._message_upload_cancelled = trans.gettext("GENERIC_MESSAGE_FILE_UPLOAD_CANCELLED")

        self._on_file_uploaded = None

    def set_on_file_uploaded(self, value: Callable) -> None:
        self._on_file_uploaded = value

    async def _handle_query(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> [None, int]:
        """Handle a query sent by buttons of the feature admin menu

        Buttons are "Upload" and "Download". Both are handled by this function.
        """

        query = update.callback_query
        user = query.from_user

        if not is_admin(user):
            logging.error(f"User {user.username} is not listed as administrator!")
            return

        if query.data == self._query_download:
            await user.send_document(get_file_as_bytes(settings.data_dir / self._filename), filename=self._filename)
            await query.edit_message_text(self._message_file_sent)
            await query.edit_message_reply_markup(get_feature_start_keyboard(self._query_main_menu))
        elif query.data == self._query_upload:
            await query.edit_message_text(self._message_awaiting_file)
            await query.edit_message_reply_markup(
                InlineKeyboardMarkup(((InlineKeyboardButton(self._upload_cancel_button_title,
                                                            callback_data=self._query_upload_cancel),),)))

            context.user_data["admin-last-message"] = query.message

            return _ADMIN_UPLOADING

    async def _handle_upload(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
        if await save_file_with_backup(update, settings.data_dir / self._filename, self._file_mime_type):
            message = context.user_data["admin-last-message"]
            await message.edit_text(self._message_file_accepted)
            await message.edit_reply_markup(get_feature_start_keyboard(self._query_main_menu))

            if self._on_file_uploaded:
                self._on_file_uploaded()

        del context.user_data["admin-last-message"]
        return ConversationHandler.END

    async def _handle_cancel_upload(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
        query = update.callback_query

        await query.edit_message_text(self._message_upload_cancelled)
        await query.edit_message_reply_markup(get_feature_start_keyboard(self._query_main_menu))

        del context.user_data["admin-last-message"]
        return ConversationHandler.END

    def register_handlers(self, application: Application, group: int):
        application.add_handler(
            ConversationHandler(
                entry_points=[CallbackQueryHandler(self._handle_query, pattern=self._query_upload)],
                states={_ADMIN_UPLOADING: [
                    MessageHandler(filters.ATTACHMENT, self._handle_upload),
                    CallbackQueryHandler(self._handle_cancel_upload, pattern=self._query_upload_cancel)]},
                fallbacks=[]),
            group=group)
        application.add_handler(CallbackQueryHandler(self._handle_query, pattern=self._query_download), group=group)

    def get_buttons(self) -> tuple[tuple[InlineKeyboardButton, ...], ...]:
        return ((InlineKeyboardButton(self._download_button_title, callback_data=self._query_download),
                 InlineKeyboardButton(self._upload_button_title, callback_data=self._query_upload)),)


class FeatureAdmin:
    def __init__(self, title: str, keyboard: tuple[tuple[InlineKeyboardButton, ...], ...]):
        self._title = title
        self._keyboard = keyboard

    @property
    def title(self) -> str:
        return self._title

    @property
    def keyboard(self):
        return self._keyboard


def get_main_keyboard() -> InlineKeyboardMarkup:
    """Return main administrator's keyboard

    The keyboard is built based on the global `buttons` sequence prepared at init time with calls to `register_button()`
    from the core module and features.
    """

    # return InlineKeyboardMarkup(buttons if buttons else [])

    buttons = []
    for index, handler in zip(range(len(_feature_admin_handlers)), _feature_admin_handlers):
        buttons.append((InlineKeyboardButton(handler().title,
                                             callback_data=_QUERY_ADMIN_FEATURE_FORMAT.format(index=index)),))
    buttons.append((InlineKeyboardButton(i18n.default().gettext("GENERIC_BUTTON_CANCEL"),
                                         callback_data=_COMMAND_ADMIN_CANCEL),))

    return InlineKeyboardMarkup(buttons)


def get_feature_start_keyboard(query_data: str) -> InlineKeyboardMarkup:
    """Return the one button keyboard that opens the main submenu of a feature

    @param query_data: query data returned by `register_feature_admin_handler()` called from the feature
    @return: inline markup that is ready to set as reply markup of a message
    """

    return InlineKeyboardMarkup(((InlineKeyboardButton(i18n.default().gettext("GENERIC_BUTTON_BACK"),
                                                        callback_data=query_data),),))


def has_attachment(update: Update, mime_type: str) -> (bool, str):
    """Check if `update` has an attachment, optionally if that attachment has the specified MIME type

    Helper function for admin functions that want to process files of certain types.  Returns True only if the current
    user is administrator, and the update has an attachment.  Optionally (if `mime_type` is not empty) ensures that the
    attachment has that MIME type.  Otherwise, returns False and a message that explains the problem.
    """

    assert is_admin(update.effective_user), "common.admin.has_attachment() is called for a non-administrator user!"

    trans = i18n.trans(update.effective_user)

    if not hasattr(update.effective_message, "document") or not update.effective_message.document:
        return False, trans.gettext("ADMIN_MESSAGE_DM_EXPECTED_REGULAR_FILE")

    document = update.effective_message.document

    if mime_type and document.mime_type != mime_type:
        return False, trans.gettext("ADMIN_MESSAGE_DM_UNEXPECTED_FILE_TYPE {expected} {actual}").format(
            actual=document.mime_type, expected=mime_type)

    return True, ""


async def save_file_with_backup(update: Update, path: pathlib.Path, expected_mime_type: str = None,
                                validate: Callable[[io.BytesIO], (bool, str)] = None) -> bool:
    """Save a file uploaded by an administrator, backing up the current version

    Returns whether a new version was saved.

    `validate` must be a callable that accepts file data as `io.BytesIO` and returns a tuple of a boolean and a string.
    If provided, should ensure that the new data could be accepted as new contents for the file without actually
    changing any files or run-time state of the bot.  The boolean indicates success, and the string contains an error
    message for the case when the validation failed.
    """

    trans = i18n.trans(update.effective_user)

    success, error_message = has_attachment(update, expected_mime_type)
    if not success:
        await reply(update, error_message, reply_markup=get_main_keyboard())
        return False

    file = await update.effective_message.document.get_file()
    data = io.BytesIO()
    await file.download_to_memory(data)
    data.seek(0)

    if validate:
        success, message = validate(data)
        if not success:
            await reply(update,
                        trans.gettext("ADMIN_MESSAGE_DM_VALIDATION_FAILED {message}").format(message=message),
                        reply_markup=get_main_keyboard())
            return False

    try:
        backup_path = path.with_suffix(".backup")
        backup_backup_path = ""

        if os.path.exists(path):
            if os.path.exists(backup_path):
                backup_backup_path = backup_path.with_suffix(".backup.backup")
                shutil.move(backup_path, backup_backup_path)

            shutil.move(path, backup_path)

        data.seek(0)
        with open(path, "wb") as out_file:
            out_file.write(data.read())

        if backup_backup_path and os.path.exists(backup_backup_path):
            os.remove(backup_backup_path)
    except OSError as e:
        await reply(update,
                    trans.gettext("ADMIN_MESSAGE_DM_OS_ERROR_WHILE_SAVING {error}".format(error=e)),
                    get_main_keyboard())
        return False

    return True


def get_file_as_bytes(path: pathlib.Path) -> io.BytesIO:
    """Return contents of the file at `path` as a byte stream"""

    with open(path, "rb") as inp:
        data = io.BytesIO(inp.read())
        return data


async def handle_command_admin(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Show the admin menu"""

    message = update.effective_message
    user = message.from_user

    if not is_admin(user):
        logging.info("User {username} tried to invoke the admin UI".format(username=user.username))
        return

    if not await talking_private(update, context):
        await safe_delete_message(context, message.id, message.chat.id)

    await send(context, user.id, text=i18n.trans(user).gettext("MESSAGE_DM_ADMIN {since} {uptime}").format(
        since=settings.start_timestamp, uptime=settings.uptime), reply_markup=get_main_keyboard())


async def _handle_command_admin_cancel(update: Update, _context: ContextTypes.DEFAULT_TYPE) -> None:
    """Cancel the /admin command sequence at the second step (sub-menu of a feature)"""

    await update.callback_query.edit_message_text(
        i18n.trans(update.effective_user).gettext("MESSAGE_DM_ADMIN_CANCELLED"))


async def _handle_admin_feature_query(update: Update, _context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query

    (index_str,) = _QUERY_ADMIN_FEATURE_RE.match(query.data).groups()
    handler = _feature_admin_handlers[int(index_str)]

    await query.edit_message_text(handler().title)
    await query.edit_message_reply_markup(
        InlineKeyboardMarkup(handler().keyboard + ((InlineKeyboardButton(i18n.default().gettext("GENERIC_BUTTON_BACK"),
                                                                         callback_data=_COMMAND_ADMIN_FEATURE_CANCEL),),)))


async def _handle_admin_feature_cancel_query(update: Update, _context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    trans = i18n.trans(update.effective_user)
    await query.edit_message_text(trans.gettext("MESSAGE_DM_ADMIN {since} {uptime}").format(
        since=settings.start_timestamp, uptime=settings.uptime))
    await query.edit_message_reply_markup(get_main_keyboard())


def register_feature_admin_handler(handler: Callable[[], FeatureAdmin]) -> str:
    global _feature_admin_handlers

    _feature_admin_handlers.append(handler)

    return _QUERY_ADMIN_FEATURE_FORMAT.format(index=len(_feature_admin_handlers) - 1)


def init(application: Application) -> None:
    application.add_handler(CommandHandler(_COMMAND_ADMIN, handle_command_admin))
    application.add_handler(CallbackQueryHandler(_handle_command_admin_cancel, pattern=_COMMAND_ADMIN_CANCEL))

    application.add_handler(CallbackQueryHandler(_handle_admin_feature_query, pattern=_QUERY_ADMIN_FEATURE_RE))
    application.add_handler(
        CallbackQueryHandler(_handle_admin_feature_cancel_query, pattern=_COMMAND_ADMIN_FEATURE_CANCEL))


def post_init():
    global feature_commands

    if not feature_commands:
        feature_commands = []

    feature_commands += [
        BotCommand(command=_COMMAND_ADMIN, description=i18n.default().gettext("COMMAND_DESCRIPTION_ADMIN"))]
