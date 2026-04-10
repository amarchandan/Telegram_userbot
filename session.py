import os
import sys
def pyro_session():
    try:
        from pyrogram import Client
    except BaseException:
        print("Installing Pyrogram...")
        os.system("pip install pyrogram tgcrypto")
        from pyrogram import Client
    try:
        with Client(name="cylix", api_id=12799559, api_hash='077254e69d93d08357f25bb5f4504580', in_memory=True) as pyro:
            ss = pyro.export_session_string()
            pyro.send_message(
                "me",
                f"`{ss}`\n\nAbove is your Pyrogram Session String for. **DO NOT SHARE it.**",
            )
            print("Session has been sent to your saved messages!")
            exit(0)
    except Exception as er:
      print("Unexpected error occurred while creating session, make sure to validate your inputs.")
      print(er)
      
pyro_session()