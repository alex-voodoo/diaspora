# Diaspora: User Directory Bot

![Telegram](https://img.shields.io/badge/Telegram-2CA5E0?logo=telegram&logoColor=white)
![License](https://img.shields.io/github/license/alex-voodoo/diaspora)
![Python](https://img.shields.io/badge/Python-3.12+-3776AB?logo=python&logoColor=white)
![Last Commit](https://img.shields.io/github/last-commit/alex-voodoo/diaspora)

Self-hosted Telegram bot built to help administrators manage expat and emigrant group chats.

## Table of Contents
- [Features](#features)
- [Installation](#installation)
- [Configuration](#configuration)
- [Upgrades](#upgrades)
- [Troubleshooting](#troubleshooting-and-error-handling)

## Features

- **[Services](src/features/services/README.md) (user directory):** Lets participants list their professional services and search offerings from peers.
- **Language moderation:** Monitors chat languages and reminds members to stick to preferred rules.
- **[Public community moderation](src/features/moderation/README.md):** Supports member-driven reporting, moderation, and automated restriction handling.
- **Antispam:** Filters spam using customizable ML/keyword models.
- **Glossary:** Explains local slang when used too frequently.
- **Listings:** Accepts classifieds from members and posts them in a dedicated channel. 

See <a href="features/README.md">README</a> in the `features` module for detailed information on other features.

## Installation

Clone this repository.

Follow the [official documentation](https://core.telegram.org/bots#how-do-i-create-a-bot) to register your bot with BotFather.

Now you have two options to run the bot: either direct mode or system service mode. The former is optimal to play with settings or to test your changes if you develop a new feature. The latter is best for production deployment.

### Direct mode

The bot runs in direct mode if the `DIASPORA_SERVICE_MODE` environment variable is not set or not equal to "1".

Create a virtual Python environment with Python version 3.12. (Older versions may work too but that is not tested.) Install `requirements.txt` in the virtual environment.

Run `python src/setup.py`. Enter the API token of your bot when asked.

To start the bot, activate the Python virtual environment and run `python src/bot.py`. The command will run indefinitely. To stop the bot gracefully, press `Ctrl+C`.

The bot sends log messages to the standard output. Bot's configuration is stored in `src/conf/settings.yaml`, and data files are put to `src/data/`.

### Linux system service mode

The bot can be registered as a Linux service in a system that runs systemd. The bot runs in service mode if the `DIASPORA_SERVICE_MODE` environment variable is set and is equal to "1", which is provided by the systemd unit configuration.

You will need superuser privileges to proceed.

Run `sudo make install` to install the systemd unit. You will be asked for the API token at this step. Use `systemctl` to control the service.

Log messages are written to `/var/log/diaspora.log`. Bot's configuration is stored in `/usr/local/etc/diaspora/settings.yaml`, and data files are put to `/var/local/diaspora/`.

## Configuration

### Mandatory setup

Now you need to configure your instance of the bot. Follow these steps to complete this process:

1. Start the bot. Find it in your Telegram client and talk to it in private. Initiate the conversation by clicking the Start button in the direct message chat. The bot will welcome you and show the buttons for its functions.
2. Find a message in the bot's log: `"Welcoming user {username} (chat ID {chat_id}), is this the admin?"` where `username` should be your Telegram username. Copy the chat ID, open the configuration file and paste that number as the new value of the `DEVELOPER_CHAT_ID` parameter.
3. Restart the bot.

Finally, complete the setup from the Telegram side.

1. Add the bot to the Telegram group that you want it to serve (aka "main chat")
2. In the main chat, grant the bot the administrator privilege to allow the bot to 1) check that the user is eligible for using it, and 2) delete certain messages in the main chat
3. In the BotFather settings, disallow chats for your bots to prevent random people from finding your bot and adding it to their groups, and disable the inline mode.
4. In the main chat, issue the `/start` command of your bot, like this: `/start@YourGroupBot`, where `YourGroupBot` is the username of the bot that you registered earlier with BotFather. The bot will send you the ID of the main chat in a private message. Note that IDs of Telegram groups can be negative. Copy that ID and paste it as the new value of the `MAIN_CHAT_ID` parameter in the configuration file.
5. Restart the bot once again. The initial configuration is complete.

### Further tuning

To tune your bot, read and edit the configuration YAML file. Restart the bot after you have changed the settings.

## Upgrades

Pull the fresh code.

If your bot is configured as a Linux service, run `sudo make install`, it will detect the running service and do a couple of extra things over the regular installation. First, it will stop the service. The existing database will be backed up, and after updating the program files it will start the service back. 

## Troubleshooting and error handling

Should any non-fatal errors occur in the bot, it will send error messages to its administrator user via private Telegram messages.

Logs may have additional information.
