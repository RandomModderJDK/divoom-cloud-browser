# hass-divoom-cloud-browser - browse the (old) divoom cloud via a website and directly add media to a folder on the server
# Copyright (C) 2025  RandomModderJDK
#
# This program is free software: you can redistribute it and/or modify
# it under the terms of the GNU Affero General Public License as
# published by the Free Software Foundation, either version 3 of the
# License, or (at your option) any later version.
#
# This program is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU Affero General Public License for more details.
#
# You should have received a copy of the GNU Affero General Public License
# along with this program.  If not, see <http://www.gnu.org/licenses/>.

import CloudAnimationBeanDecoder
import json
import os
import logging

# --- Divoom Cloud Auth Variables ---
DIV_USER_ID = 0
DIV_TOKEN = 0
DIV_LOGIN_EMAIL = ""
DIV_LOGIN_PASSWORD = ""

CONFIG_FILE = 'auth.json'
import requests
def main():
    # there is no login needed for the old cloud
    #if DIV_TOKEN == 0 or DIV_USER_ID == 0:
    #    if not login():
    #        logging.warning("Login failed -> return early")
    #        return

    art_list, total_pages = CloudAnimationBeanDecoder.fetch_cloud_gallery_list_v1()
    for i, artwork in enumerate(art_list):
        file_id = artwork.get("FileId")
        if not file_id: continue
        payload = {
            "FileId": file_id,
        }

        headers = {'Connection': 'close', 'Content-Type': 'application/json; charset=utf-8', 'User-Agent': 'okhttp/3.12.13',
                   'Accept-Encoding': 'gzip'}
        try:
            r = requests.post("https://app.divoom-gz.com/Cloud/GetFileData", json=payload, headers=headers, timeout=10)
            data = r.json()

            if data.get("ReturnCode") == 0:
                logging.info(data)
                pass
            else:
                logging.error(f"API Error: {data.get('ReturnMessage')}")
        except Exception as e:
            logging.error(f"Fetch error: {e}")
            return [], 1
        print(artwork)

# Login & Auth

def load_config():
    global DIV_USER_ID, DIV_TOKEN, DIV_LOGIN_EMAIL, DIV_LOGIN_PASSWORD
    if os.path.exists(CONFIG_FILE):
        with open(CONFIG_FILE, 'r') as f:
            config_data = json.load(f)
            #rss_feed_urls = config_data.get('rss_feeds', [])
            #calendar_urls = config_data.get('calendar_urls', [])
            DIV_LOGIN_EMAIL = config_data.get('divoom_email', 'a')
            DIV_LOGIN_PASSWORD = config_data.get('divoom_password', '')
            DIV_USER_ID = config_data.get('divoom_user_id', 0)
            DIV_TOKEN =  config_data.get('divoom_token', '')

            return config_data
    return {}

def save_config(data):
    global DIV_USER_ID, DIV_TOKEN, DIV_LOGIN_EMAIL, DIV_LOGIN_PASSWORD
    #data['rss_feeds'] = rss_feed_urls
    #data['calendar_urls'] = calendar_urls
    data['divoom_email'] = DIV_LOGIN_EMAIL
    data['divoom_password'] = DIV_LOGIN_PASSWORD
    if DIV_USER_ID != 0: data['divoom_user_id'] = DIV_USER_ID
    if DIV_TOKEN != "": data['divoom_token'] = DIV_TOKEN

    with open(CONFIG_FILE, 'w') as f:
        json.dump(data, f, indent=4)

app_config = load_config()

def login() -> bool:
    global DIV_USER_ID, DIV_TOKEN, DIV_LOGIN_EMAIL, DIV_LOGIN_PASSWORD
    save_config(app_config)
    login_result = CloudAnimationBeanDecoder.divoom_cloud_login(DIV_LOGIN_EMAIL, DIV_LOGIN_PASSWORD)
    if login_result:
        user_id, token = CloudAnimationBeanDecoder.divoom_cloud_login(DIV_LOGIN_EMAIL, DIV_LOGIN_PASSWORD)
        DIV_USER_ID = user_id
        DIV_TOKEN = token
        save_config(app_config)
        return True
    else:
        logging.error("Login failed")
        return False

if __name__ == '__main__':
    main()

