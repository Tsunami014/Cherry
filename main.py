import os
from slack_bolt import App

DEBUG = True

ENV_F = {}
if os.path.exists(".env"):
    with open(".env") as f:
        ENV_F = {pt[0]: pt[2] for ln in f if (conts := ln.partition('#')[0].strip()) and (pt := conts.partition('='))}
env = lambda nam: os.environ[nam] if nam in os.environ else ENV_F[nam]
env_fallb = lambda nam, deflt: os.environ[nam] if nam in os.environ else ENV_F.get(nam, deflt)


app = App(
    token=env("SLACK_BOT_TOKEN"),
    signing_secret=env("SLACK_SIGNING_SECRET"),
)
CHANNEL = env("CHANNEL_ID")
CHANNEL_NAME = env("CHANNEL_NAME")

dm_channel = lambda client, userid: client.conversations_open(users=userid)["channel"]["id"]


@app.action("approve")
def handle_approve(ack, respond, body, client, action):
    ack()
    requester = action['value']
    approver = body["user"]["id"]

    try:
        client.conversations_invite(channel=CHANNEL, users=requester)
    except Exception as e:
        if getattr(e, "response", None) and e.response.get("error") == "already_in_channel":
            pass
        else:
            raise

    respond(
        replace_original=True,
        text=f'<@{requester}> has been approved! Welcome!\n(Approved by <@{approver}>)',
        blocks=[
            {
                "type": "section",
                "text": {"type": "mrkdwn", "text": f"<@{requester}> has been approved! Welcome!"},
            },
            {
                "type": "context",
                "block_id": "custom_footer_chip",
                "elements": [
                    {
                        "type": "mrkdwn",
                        "text": f'Approved by <@{approver}>',
                        "verbatim": False
                    },
                ],
            },
        ]
    )
    client.chat_postMessage(
        channel=dm_channel(client, requester),
        text=f"Your request to join <#{CHANNEL}> has been approved! Welcome!",
    )

@app.action("deny")
def handle_deny(ack, respond, body, client, action):
    ack()
    requester = action['value']
    denier = body['user']['id']

    respond(
        replace_original=True,
        text=f"<@{requester}> has been denied.\n(Denied by <@{denier}>)",
        blocks=[
            {
                "type": "section",
                "text": {"type": "mrkdwn", "text": f"<@{requester}> has been denied."},
            },
            {
                "type": "context",
                "block_id": "custom_footer_chip",
                "elements": [
                    {
                        "type": "mrkdwn",
                        "text": f'Denied by <@{denier}>',
                        "verbatim": False
                    },
                ],
            },
        ]
    )
    client.chat_postMessage(
        channel=dm_channel(client, requester),
        text=f"Your request to join #{CHANNEL_NAME} has been denied.",
    )


@app.command(env("JOIN_COMMAND"))
def join_command(ack, body, client, command):
    ack()
    requester = command['user_id']
    client.chat_postMessage(
        channel=CHANNEL,
        text=f"<@{requester}> wants to join",
        blocks=[
            {
                "type": "section",
                "text": {"type": "mrkdwn", "text": f"<@{requester}> wants to join"},
            },
            {
                "type": "actions",
                "elements": [
                    {
                        "type": "button",
                        "text": {"type": "plain_text", "text": "Approve"},
                        "style": "primary",
                        "action_id": "approve",
                        "value": requester,
                    },
                    {
                        "type": "button",
                        "text": {"type": "plain_text", "text": "Deny"},
                        "style": "danger",
                        "action_id": "deny",
                        "value": requester,
                    },
                ],
            },
        ]
    )
    client.chat_postMessage(
        channel=dm_channel(client, command["user_id"]),
        text=f"Your request to join #{CHANNEL_NAME} has been sent!",
    )


if __name__ == "__main__":
    if env_fallb("SOCKET_MODE", 1):
        from slack_bolt.adapter.socket_mode import SocketModeHandler
        SocketModeHandler(app, env("SLACK_APP_TOKEN")).start()
    else:
        app.start(port=int(env_fallb("PORT", 3000)))
