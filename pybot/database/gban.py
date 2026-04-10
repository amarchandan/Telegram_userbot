# 🔁 Add User(s) to G_BAN
def add_to_gban(adapter, *user_ids):
    user_ids = list(user_ids)
    existing = adapter.get("G_BAN") or []
    updated = list(set(existing + user_ids))
    adapter.set("G_BAN", updated)
    print(f"✅ Added: {user_ids} to G_BAN")

# 🗑️ Remove User(s) from G_BAN
def remove_from_gban(adapter, *user_ids):
    existing = adapter.get("G_BAN") or []
    updated = [uid for uid in existing if uid not in user_ids]
    adapter.set("G_BAN", updated)
    print(f"🗑️ Removed: {user_ids} from G_BAN")

# ❌ Clear All G_BAN
def clear_gban(adapter):
    adapter.delete("G_BAN")
    print("🚮 G_BAN list cleared!")

# 🔍 Check if User is in G_BAN
def is_banned(adapter, user_id):
    existing = adapter.get("G_BAN") or []
    return user_id in existing

# 📋 View All Banned Users
def view_gban(adapter):
    user_ids = adapter.get("G_BAN") or []
    print(f"📋 G_BAN List: {user_ids}")
    return user_ids
