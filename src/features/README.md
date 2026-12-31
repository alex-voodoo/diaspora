# Features

## Feature index

This module contains isolated bot features.

**[Antispam](antispam.py)** detects and deletes spam messages

**[Bazaar](bazaar/README.md)** publishes users' listings in a dedicated Telegram channel

**[Glossary](glossary.py)** maintains an explanatory dictionary for a set of specific words that are used in the community but can be confusing to newcomers.  The feature detects such words in the discussion, highlights messages where these words are found, and can provide explanations.

**[Macros](maсros.py)** allows administrators to configure a set of pre-defined messages (macros) and send them to the chat on behalf of the bot.

**[Moderation](moderation/README.md)** implements public-driven moderation that aims at making the community self-regulated

**[Services](services/README.md)** manages the user directory.  It cannot be disabled (so far).

## Design considerations

- If a feature is simple and compact, it can be implemented in a single file. Otherwise, it should be a submodule.
- Translatable strings and feature settings should have `FEATURE_` prefix, where FEATURE is the name of the feature. One exception to this is generic elements that are reused by many features, see the UI guide section below.
- A feature should have `init()` and `post_init()` functions that will be called from the main program at init and post-init stages of the bot, accordingly.  If the feature is disabled, those functions should return early, before initialising data or adding any handlers to the application.  
- Should the feature store persistent data in files, these files should reside in the directory returned by `Settings.data_dir`, and their names should have `feature_` prefix, where `feature` is the name of the feature

## UI guide

- Generic elements should be reusable if possible. Strings for such elements should not have the feature-specific prefix. As an example, see Cancel and OK buttons (`GENERIC_BUTTON_CANCEL` and `GENERIC_BUTTON_OK`, respectively).
- In keyboards that ask for binary response, such as proceed or cancel, accept or reject, etc., negative response button ("No", "Cancel", "Reject") should be on the left, and positive one ("Yes", "Proceed", "Accept") should be on the right.
- Keyboards not dangle. After the user has pressed a button, bot's response should update the markup.
