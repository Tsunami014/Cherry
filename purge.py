import os
import time

from slack_bolt import App
from slack_sdk.errors import SlackApiError

# Set the PURGE_USER_ID env

ENV_F = {}
if os.path.exists(".env"):
    with open(".env") as f:
        ENV_F = {pt[0]: pt[2] for ln in f if (conts := ln.partition('#')[0].strip()) and (pt := conts.partition('='))}
env = lambda nam: os.environ.get(nam, ENV_F[nam])

app = App(token=env("SLACK_BOT_TOKEN"))


def get_bot_user_id(client) -> str:
    return client.auth_test()["user_id"]


def call_with_retry(fn, **kwargs):
    """Call a Slack API method, sleeping and retrying on rate limits."""
    while True:
        try:
            return fn(**kwargs)
        except SlackApiError as e:
            if e.response.status_code == 429:
                wait = int(e.response.headers.get("Retry-After", 1))
                time.sleep(wait)
                continue
            raise


def delete_bot_messages(client, channel_id: str) -> int:
    bot_user_id = get_bot_user_id(client)
    deleted = 0

    def delete_if_mine(msg):
        nonlocal deleted
        if msg.get("user") == bot_user_id:
            try:
                call_with_retry(client.chat_delete, channel=channel_id, ts=msg["ts"])
                deleted += 1
            except SlackApiError as e:
                print(f"Could not delete {msg['ts']}: {e.response['error']}")

    cursor = None
    while True:
        resp = call_with_retry(
            client.conversations_history,
            channel=channel_id,
            cursor=cursor,
            limit=200,
        )

        for msg in resp["messages"]:
            delete_if_mine(msg)

            # Thread replies don't appear in conversations_history,
            # so fetch them for any message that starts a thread.
            if msg.get("reply_count", 0) > 0:
                t_cursor = None
                while True:
                    replies = call_with_retry(
                        client.conversations_replies,
                        channel=channel_id,
                        ts=msg["ts"],
                        cursor=t_cursor,
                        limit=200,
                    )
                    for reply in replies["messages"]:
                        if reply["ts"] != msg["ts"]:  # skip the parent, handled above
                            delete_if_mine(reply)
                    t_cursor = replies.get("response_metadata", {}).get("next_cursor")
                    if not t_cursor:
                        break

        cursor = resp.get("response_metadata", {}).get("next_cursor")
        if not cursor:
            break

    return deleted


# Trigger it with the slash command
@app.command(env("JOIN_COMMAND"))
def handle_clean(ack, command, client, respond):
    ack()
    if command["user_id"] != env("PURGE_USER_ID"):
        respond("Sorry, you're not authorized to run this command.")
        return
    channel_id = command["channel_id"]
    count = delete_bot_messages(client, channel_id)
    respond(f"Deleted {count} bot message(s).")


if __name__ == "__main__":
    from slack_bolt.adapter.socket_mode import SocketModeHandler

    SocketModeHandler(app, env("SLACK_APP_TOKEN")).start()
