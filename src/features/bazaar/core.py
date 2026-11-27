"""
Classifieds

Allows users to post listings in a special channel.

Adds a /bazaar command.

Sending a listing is a three-step process:
1. Issue the /bazaar command. The bot displays the intro message with buttons to send a listing, to display information,
   and to cancel the operation.
2. Send a message that will be the new listing. The bot responds with a confirmation message and buttons to cancel or
   proceed. At this time the user's message can be edited if necessary.
3. Confirm the listing by pressing the OK button. The bot forwards the message to the channel and notifies users in the
   main chat.
"""

import datetime
import logging

from telegram import BotCommand, InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.constants import ChatType
from telegram.ext import (Application, CallbackQueryHandler, CommandHandler, ContextTypes, ConversationHandler,
                          filters, MessageHandler)

from common import bot, checks, commands, i18n, messaging_helpers, util
from common.settings import settings

_COMMAND_BAZAAR = "bazaar"
_QUERY_BAZAAR_CANCEL, _QUERY_BAZAAR_CONFIRM = "bazaar-cancel", "bazaar-confirm"
_AWAITING_POST = 1

_FORWARD_JOB, _FROM_CHAT_ID, _MEDIA_GROUP_ID, _MESSAGE_IDS, _START_MESSAGE, _TRANSLATION = (
    "forward-job", "from-chat-id", "media-group-id", "message-ids", "start-message", "translation")


async def _capture_channel_id(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """The auxiliary handler that tells the bot owner the ID of a channel that the bot observes

    This handler is only registered if the BAZAAR_CHANNEL_ID setting is not set. It is triggered by mentioning the bot
    in the channel, and sends the ID of that channel to the developer, so that they can update settings.
    """

    assert settings.BAZAAR_CHANNEL_ID == 0

    if update.effective_chat.type != ChatType.CHANNEL:
        return
    await bot.send(context, settings.DEVELOPER_CHAT_ID,
                   i18n.default().gettext("BAZAAR_MESSAGE_DM_ADMIN_BAZAAR_CHANNEL_ID {channel_id}").format(
                       channel_id=update.effective_chat.id))


async def _handle_command_bazaar(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Start the conversation that will result in a listing posted in the channel

    Does the initial checks:
    - The user must be found in the main chat
    - This must be a private conversation

    Then responds with an invitation to send the message that will be forwarded to the channel. The invitation has a
    Cancel button so the user can interrupt the process.
    """

    user = update.effective_user

    if (not await messaging_helpers.talking_private(update, context)
            or not await checks.is_member_of_chat(settings.MAIN_CHAT_ID, user, context)):
        return ConversationHandler.END

    trans = i18n.trans(user)

    context.user_data[_COMMAND_BAZAAR] = {
        _FROM_CHAT_ID: update.effective_chat.id,
        _TRANSLATION: trans,
        _MESSAGE_IDS: [],
        _START_MESSAGE: await bot.send(context, update.effective_chat.id, trans.gettext("BAZAAR_MESSAGE_DM_INTRO"),
                                       InlineKeyboardMarkup(
                                           ((InlineKeyboardButton(trans.gettext("GENERIC_BUTTON_CANCEL"),
                                                                  callback_data=_QUERY_BAZAAR_CANCEL),),)))
    }
    return _AWAITING_POST


async def _handle_query_cancel_command_bazaar(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    if _COMMAND_BAZAAR in context.user_data:
        del context.user_data[_COMMAND_BAZAAR]
    await update.callback_query.edit_message_text(
        i18n.trans(update.effective_user).gettext("BAZAAR_MESSAGE_DM_CANCELLED"))
    return ConversationHandler.END


def _add_media(context: ContextTypes.DEFAULT_TYPE, message_id: int, immediate: bool) -> None:
    data = context.user_data[_COMMAND_BAZAAR]
    data[_MESSAGE_IDS].append(message_id)
    if _FORWARD_JOB in data:
        data[_FORWARD_JOB].schedule_removal()
    delay = datetime.timedelta(milliseconds=1) if immediate else datetime.timedelta(seconds=1)
    data[_FORWARD_JOB] = context.job_queue.run_once(_confirm_listing, delay, data=data)


async def _handle_first_listing_message(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int | None:
    """Handle the first message in the conversation started by /bazaar command

    The first message always comes into the listing. More can come if the current message has media_group_id, these
    are handled by _handle_potential_listing_addition
    """

    data = context.user_data[_COMMAND_BAZAAR]
    await data[_START_MESSAGE].edit_reply_markup(None)

    if update.effective_message.media_group_id is not None:
        data[_MEDIA_GROUP_ID] = update.effective_message.media_group_id

    _add_media(context, update.effective_message.id, update.effective_message.media_group_id is None)

    return ConversationHandler.END


async def _handle_potential_listing_addition(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle a normal message that comes after the initial listing was accepted

    All messages that come after the initial message and have the same media_group_id are added to the list of messages
    that will be forwarded in the end. Telegram automatically shows such list as a group in the target channel.
    """

    if (update.effective_chat is None
            or update.effective_chat.type != ChatType.PRIVATE
            or update.edited_message
            or update.effective_message is None
            or _COMMAND_BAZAAR not in context.user_data):
        return

    data = context.user_data[_COMMAND_BAZAAR]
    if (update.effective_message.media_group_id is None
            or update.effective_message.media_group_id != data[_MEDIA_GROUP_ID]):
        return

    _add_media(context, update.effective_message.id, False)


async def _confirm_listing(context: ContextTypes.DEFAULT_TYPE) -> None:
    """Ask the user for the final confirmation"""

    data = context.job.data
    trans = data[_TRANSLATION]
    await bot.send(context, data[_FROM_CHAT_ID],
                   trans.gettext("BAZAAR_MESSAGE_DM_CONFIRM_LISTING"),
                   InlineKeyboardMarkup(
                       ((InlineKeyboardButton(trans.gettext("GENERIC_BUTTON_CANCEL"),
                                              callback_data=_QUERY_BAZAAR_CANCEL),
                         InlineKeyboardButton(trans.gettext("GENERIC_BUTTON_OK"),
                                              callback_data=_QUERY_BAZAAR_CONFIRM)),
                        )))


async def _handle_query_bazaar_confirm(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle the case when the user clicked the OK button in the dialog asking if the listing is ready"""

    data = context.user_data[_COMMAND_BAZAAR]
    forwarded = await context.bot.forward_messages(settings.BAZAAR_CHANNEL_ID, data[_FROM_CHAT_ID], data[_MESSAGE_IDS])
    logging.info(forwarded)
    first_forwarded_message_id = forwarded[0].message_id
    logging.info(f"Forwarded a listing from {util.log_format_user(update.effective_user)}. "
                 f"{first_forwarded_message_id} is the ID of the first message, {len(forwarded)} message(s) total.")

    chat = await context.bot.get_chat(settings.BAZAAR_CHANNEL_ID)

    trans = i18n.trans(update.effective_user)
    await update.effective_message.edit_text(trans.gettext("BAZAAR_MESSAGE_DM_LISTING_SENT {channel_url}").format(
        channel_url=chat.username))

    if settings.BAZAAR_NOTIFY_MAIN_CHAT:
        if chat.username is not None:
            await bot.send(context, settings.MAIN_CHAT_ID,
                           trans.gettext("BAZAAR_MESSAGE_MC_LISTING_SENT {channel_id} {message_id}").format(
                               channel_id=chat.username, message_id=first_forwarded_message_id))

    del context.user_data[_COMMAND_BAZAAR]


def init(application: Application, group: int):
    """Prepare the feature as defined in the configuration"""

    if not settings.BAZAAR_ENABLED or settings.BAZAAR_CHANNEL_ID == 0:
        return

    application.add_handler(
        ConversationHandler(
            entry_points=[CommandHandler(_COMMAND_BAZAAR, _handle_command_bazaar)],
            states={_AWAITING_POST: [
                MessageHandler(filters.TEXT | filters.ATTACHMENT, _handle_first_listing_message),
                CallbackQueryHandler(_handle_query_cancel_command_bazaar, pattern=_QUERY_BAZAAR_CANCEL)]},
            fallbacks=[]),
        group=group)
    application.add_handler(MessageHandler(filters.TEXT | filters.ATTACHMENT, _handle_potential_listing_addition),
                            group=group)
    application.add_handler(CallbackQueryHandler(_handle_query_cancel_command_bazaar, pattern=_QUERY_BAZAAR_CANCEL),
                            group=group)
    application.add_handler(CallbackQueryHandler(_handle_query_bazaar_confirm, pattern=_QUERY_BAZAAR_CONFIRM),
                            group=group)


def post_init(application: Application, group: int):
    """Post-init"""

    if not settings.BAZAAR_ENABLED:
        return

    if settings.BAZAAR_CHANNEL_ID == 0:
        application.add_handler(MessageHandler(filters.Mention(application.bot.name), _capture_channel_id), group=group)
    else:
        commands.register_for_user(
            BotCommand(command=_COMMAND_BAZAAR, description=i18n.default().gettext("BAZAAR_BAZAAR_COMMAND_DESCRIPTION")))
