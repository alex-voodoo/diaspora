from telegram import BotCommand

_admin_commands = []
_user_commands = []


def register_for_admin(command: BotCommand) -> None:
    global _admin_commands
    _admin_commands.append(command)


def for_admin() -> list[BotCommand]:
    return _admin_commands


def register_for_user(command: BotCommand) -> None:
    global _user_commands
    _user_commands.append(command)


def for_user() -> list[BotCommand]:
    return _user_commands
