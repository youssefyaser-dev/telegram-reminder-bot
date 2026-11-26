# telegram-reminder-bot

A Telegram bot that sends reminders. It uses long polling and only the Python standard library (3.8+).

## Setup

1. Create a bot with @BotFather in Telegram and copy the token.
2. Run it:

       BOT_TOKEN=123456:your-token python3 bot.py

## Commands

- `/remind 10m call the bank` : units are `s`, `m`, `h`, `d`
- `/list` : pending reminders in this chat
- `/help`

## Tests

    python3 test_bot.py

The tests run the bot against a local fake Telegram API, so they need no token or network. I have not run it against the live Telegram service in this repository's tests.

## Limits

Reminders are stored in memory and are lost on restart. A reminder fires on the next polling cycle after it is due (up to about 20 seconds late).
