# Cherry
The Slack bot for gating private channels :)

## Running
You will need python >= 3.11 and to pip install the `requirements.txt`

You will also need to have copied `.env.example` to `.env` and changed what you need.

The bot needs the following permissions:
- `chat:write` for sending messages to the channel asking to join or not
- `commands` for the join command
- `groups:write` for adding people
- `im:write` for dming about requests

You will also need to add the slash command in the bot settings page thing.

To run, just run `main.py`. There may need to be more complex instructions if you don't want to use the sockets mode (which is the default), but I don't care.
