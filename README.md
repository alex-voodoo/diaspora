# Diaspora

![Telegram](https://img.shields.io/badge/Telegram-2CA5E0?logo=telegram&logoColor=white)
[![License](https://img.shields.io/github/license/alex-voodoo/diaspora)](https://github.com/alex-voodoo/diaspora/blob/main/LICENSE.md)
[![Python](https://img.shields.io/badge/Python-3.12+-3776AB?logo=python&logoColor=white)](https://www.python.org/downloads/)
[![Last Commit](https://img.shields.io/github/last-commit/alex-voodoo/diaspora)](https://github.com/alex-voodoo/diaspora/commits/main)
[![Tests](https://github.com/alex-voodoo/diaspora/actions/workflows/tests.yml/badge.svg)](https://github.com/alex-voodoo/diaspora/actions/workflows/tests.yml)

Telegram bot built to help administrators manage expat and emigrant group chats.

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
- **[Listings](src/features/bazaar/README.md):** Accepts classifieds from members and posts them in a dedicated channel. 

Check the [features documentation](src/features/README.md) for deeper technical details on individual modules.

## Installation

Clone this repository.

Follow the [official documentation](https://core.telegram.org/bots#how-do-i-create-a-bot) to register your bot with BotFather. Get the API token ready for the next step.

Choose one of three deployment options:

### Docker (Recommended)

The bot runs in an isolated container without installing Python dependencies on the host.

1. Build the Docker image:
   ```bash
   docker build -t diaspora-bot .
   ```
2. Generate the initial configuration file (enter your API token when prompted):
   ```bash
   docker run -it --rm -v "$(pwd)/src/conf:/app/src/conf:z" diaspora-bot python src/setup.py
   ```
3. Start the bot in the background:
   ```bash
   docker run -d --name diaspora-bot --restart unless-stopped \
     -v "$(pwd)/src/conf:/app/src/conf:z" \
     -v "$(pwd)/src/data:/app/src/data:z" \
     diaspora-bot
   ```
4. View logs (needed during initial setup to find your admin `chat ID`):
   ```bash
   docker logs -f diaspora-bot
   ```

Configuration is stored in `./src/conf/settings.yaml`, and data files are persisted in `./src/data/`.

### Linux system service mode

The bot can be registered as a Linux service in a system that runs systemd. The bot runs in service mode if the `DIASPORA_SERVICE_MODE` environment variable is set and is equal to "1", which is provided by the systemd unit configuration.

You will need superuser privileges to proceed.

Run `sudo make install` to install the systemd unit. You will be asked for the API token at this step. Use `systemctl` to control the service.

Essential files can be found at the following locations:
- **Logs:** `/var/log/diaspora.log`
- **Configuration:** `/usr/local/etc/diaspora/settings.yaml`
- **Data files:** `/var/local/diaspora/`

### Direct mode (development and testing)

The bot runs in direct mode if the `DIASPORA_SERVICE_MODE` environment variable is not set or not equal to "1".

Create a virtual Python environment with Python version 3.12. (Older versions may work too but that is not tested.) Install `requirements.txt` in the virtual environment, then run the setup script to render the configuration file. You will be asked for the API token at the last step:
   ```bash
   python3.12 -m venv venv
   source venv/bin/activate
   pip install -r requirements.txt
   python src/setup.py
   ```

To start the bot, activate the Python virtual environment and run `python src/bot.py`. The command will run indefinitely. To stop the bot gracefully, press `Ctrl+C`.

The bot sends log messages to the standard output. Configuration and data are kept in the subdirectories:
- **Configuration:** `src/conf/settings.yaml`
- **Data files:** `src/data/`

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

To tune your bot, read and edit the configuration YAML file. Restart the bot after you have changed the settings, according to your deployment mode:
- **Docker:** Run `docker restart diaspora-bot`
- **Linux system service:** Run `sudo systemctl restart diaspora`
- **Direct mode:** Terminate the process by pressing `Ctrl+C`, then start it again

## Upgrades

Pull the fresh code (`git pull`), then update the configuration according to your deployment mode:

- **Docker:** Rebuild and restart the container.
  ```bash
  docker build -t diaspora-bot .
  docker stop diaspora-bot && docker rm diaspora-bot
  docker run -d --name diaspora-bot --restart unless-stopped \
    -v "$(pwd)/src/conf:/app/src/conf:z" \
    -v "$(pwd)/src/data:/app/src/data:z" \
    diaspora-bot
  ```
- **Linux system service:** Run `sudo make install`, it will stop the service, back up the database, update files, and then start the service back. 

## Troubleshooting and error handling

Should any non-fatal errors occur in the bot, it will send error messages to its administrator user via private Telegram messages.

Logs may have additional information.
