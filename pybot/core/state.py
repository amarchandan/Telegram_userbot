from pyrogram.types import ChatPrivileges

clients = []
command_registry = []
live_clients = []
privileges = ChatPrivileges(
        can_manage_chat=True,
        can_delete_messages=True,
        can_restrict_members=True,
        can_invite_users=True,
        can_pin_messages=True,
        can_manage_video_chats=True,
        can_change_info=True,
        can_post_messages=True,
        can_edit_messages=True,
        can_promote_members=True,
        is_anonymous=False
    )