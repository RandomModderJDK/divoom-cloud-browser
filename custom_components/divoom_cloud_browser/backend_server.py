# divoom-cloud-browser - browse the (old) divoom cloud via a website and directly add media to a folder on the server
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

import io
import urllib.parse
from io import BytesIO
from time import sleep

import httpx
import requests
import requests_async

from .CloudAnimationBeanDecoder import divoom_cloud_login, DIV_FILE_URL, PixelBeanDecoder, fetch_cloud_gallery_list_v1
import json
import os
import logging

import asyncio
from flask import Flask, render_template, jsonify, send_file, request
from flask_caching import Cache
from PIL import Image

# --- Divoom Cloud Auth Variables ---
DIV_USER_ID = 0
DIV_TOKEN = 0
DIV_LOGIN_EMAIL = ""
DIV_LOGIN_PASSWORD = ""

CONFIG_FILE = 'auth.json'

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
            DIV_TOKEN = config_data.get('divoom_token', '')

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
    login_result = divoom_cloud_login(DIV_LOGIN_EMAIL, DIV_LOGIN_PASSWORD)
    if login_result:
        user_id, token = divoom_cloud_login(DIV_LOGIN_EMAIL, DIV_LOGIN_PASSWORD)
        DIV_USER_ID = user_id
        DIV_TOKEN = token
        save_config(app_config)
        return True
    else:
        logging.error("Login failed")
        return False

EXPORT_TO_HA_FOLDER="pixelart"

# 100,000 elements should be equivalent to 0.5GB -> this should hold 0.25GB for 50,000
cache = Cache(config={'CACHE_TYPE': 'SimpleCache', "CACHE_THRESHOLD": 50000, "CACHE_DEFAULT_TIMEOUT": 300})
script_dir = os.path.dirname(os.path.abspath(__file__))
app = Flask(__name__, template_folder=script_dir+"/templates")
cache.init_app(app)


@app.route('/')
def hello_world():
    return render_template("index.html")

# return gif or png to the client
@app.route('/export/<path:file_id>')
@cache.cached(timeout=31536000) # cache on the server
async def cdn(file_id):

    result = await download_and_export_as_png_or_gif_send_file_response(file_id)
    if isinstance(result, str): # todo: return the error messages
        return jsonify({'success': False, 'msg': result})

    return result

# same as "export" endpoint but save the images in the EXPORT_TO_HA_FOLDER on the backend
@app.route('/export_to_ha/<name>/<path:file_id>')
async def save_on_server(name, file_id):
    global EXPORT_TO_HA_FOLDER
    # TODO: utilize the cache from flask that must have cached this requests because nobody would export a random id to ha
    result = await download_and_export_as_png_or_gif_send_file_response(file_id, file_prefix=name, server_save_dir=EXPORT_TO_HA_FOLDER)
    if not isinstance(result, str):
        return jsonify({'success': False, 'msg': result})

    return jsonify({'success': True, 'file_name': result})

async def download_and_export_as_png_or_gif_send_file_response(file_id, file_name="", file_prefix="", server_save_dir=None):
    """download .dat, extract frames, and update the button."""
    safe_name = None
    try:
        # Check Cache
        #if str(file_id) in self.artwork_thumbnails:
        #    thumb_img = self.artwork_thumbnails[str(file_id)]
        #    self.after(0, lambda: btn_widget.configure(image=thumb_img, text=""))
        #    return

        if app.debug and server_save_dir is None:
            server_save_dir = "pixelart_server_export"

        url = f"{DIV_FILE_URL}/{file_id}"
        resp = await requests_async.get(url, timeout=100)

        if resp.status_code == 200:
            pixel_bean = PixelBeanDecoder.decode_stream(io.BytesIO(resp.content))

            if pixel_bean:
                # Sanitize filename
                safe_name = "".join(c for c in file_name if c.isalnum() or c in (" ", "_", "-")).rstrip()
                if not safe_name or safe_name == "":
                    safe_name = urllib.parse.quote_plus(file_prefix+ "#" +file_id).replace("%", "_") # replace the percent symbol because home assistant cannot show images with percent in it

                img_io = BytesIO()
                if pixel_bean.total_frames > 1:
                    # Save as GIF
                    frames: list[Image.Image] = []
                    for i in range(1, pixel_bean.total_frames + 1):
                        frames.append(pixel_bean.get_frame_image(i).convert("RGB"))

                    duration_ms = max(30, pixel_bean.speed)  # Divoom speed is in ms
                    frames[0].save(img_io, "GIF", save_all=True, append_images=frames[1:], duration=duration_ms, loop=0)
                    if app.debug or server_save_dir is not None:
                        if not os.path.exists(server_save_dir): os.makedirs(server_save_dir)
                        safe_name = safe_name + ".gif"
                        img_io.seek(0)
                        with open(server_save_dir + "/" + safe_name, "wb") as f:
                            f.write(img_io.read())
                        logging.info("[Thumb] Saved gif to "+server_save_dir+"/"+safe_name)

                    if app.debug or server_save_dir is None:
                        img_io.seek(0)
                        return send_file(img_io, mimetype='image/gif', download_name=safe_name + ".gif", max_age=31536000)
                else:
                    # Save as PNG
                    img: Image.Image = pixel_bean.get_frame_image(1)

                    if app.debug or server_save_dir is not None:
                        if not os.path.exists(server_save_dir): os.makedirs(server_save_dir)
                        safe_name = safe_name + ".png"
                        img_io.seek(0)
                        img.save(server_save_dir+"/"+safe_name, "PNG")

                    if app.debug or server_save_dir is None:
                        img.save(img_io, "PNG")
                        img_io.seek(0)
                        # Cache-Control: max-age=31536000, immutable
                        return send_file(img_io, mimetype='image/png', download_name=safe_name + ".png", max_age=31536000)
            else:
                logging.warning(f"[Thumb] Decode returned None for {file_id}")
        else:
            logging.warning(f"[Thumb] HTTP {resp.status_code} for {file_id}")

    except Exception as e:
        logging.warning(f"[Thumb] Failed for {file_id}", exc_info=e)
    return safe_name

@app.route('/metadata_list')
def list_category():
    start_no = request.args.get("start_no", type=lambda v: None if v is None else int(v)+1)
    end_no = request.args.get("end_no", type=lambda v: None if v is None else int(v)+1)
    category = request.args.get("category", type=lambda v: None if v is None else int(v))
    pixel_size = request.args.get("pixel_size", 11, type=int)

    response = jsonify({'success': False})
    if pixel_size == 11:
        logging.debug("Pixel size is 11")
        art_list, _total_pages = fetch_cloud_gallery_list_v1(start_num=start_no, end_num=end_no, category=category)
        response = jsonify({'success': True, 'data': art_list})
    return response


async def test_meta_list_and_export():
    # there is no login needed for the old cloud
    #if DIV_TOKEN == 0 or DIV_USER_ID == 0:
    #    if not login():
    #        logging.warning("Login failed -> return early")
    #        return
    sleep(3)
    logging.info("Testing metadata_list endpoint")
    r = requests.get('http://127.0.0.1:5000/metadata_list', json={"pixel_size": 11, "start_no":6*24, "end_no":7*24})
    try:
        data = r.json()
    except requests.exceptions.JSONDecodeError as e:
        logging.error("metadata_list endpoint response: {}".format(r.text))
        assert False
    assert data['success']
    remote_art_list = data['data']

    local_art_list, total_pages = fetch_cloud_gallery_list_v1(start_num=6 * 24, end_num=7 * 24)
    for i, remote_artwork_metadata in enumerate(remote_art_list):
        assert remote_artwork_metadata == local_art_list[i]

    if not os.path.exists("pixelart_client_export"): os.mkdir("pixelart_client_export")
    async with httpx.AsyncClient() as session:
        # don't request everything at once for readability
        await asyncio.gather(*[request_readable_exported_file(session, remote_artwork_metadata) for remote_artwork_metadata in remote_art_list], return_exceptions=True)
        #for remote_artwork_metadata in remote_art_list: await request_readable_exported_file(session, remote_artwork_metadata)

    logging.info("Done testing metadata_list & export endpoint")

async def request_readable_exported_file(session, remote_artwork_metadata):
    async with session.stream("GET", 'http://127.0.0.1:5000/export/{}'.format(remote_artwork_metadata["FileId"])) as r:
        # todo: check for status code
        mimetype = r.headers.get("Content-Type")
        if mimetype == "application/json":
            r.aread()
            error_msg = r.json()['msg']
            logging.error(f"Could not get media file with file id - error message: {error_msg}")
            assert False
        if mimetype != "image/png" and mimetype != "image/gif":
            logging.error(f"Could not get media file with file id - the mimetype {mimetype} is unknown")
            assert False
        logging.info("content-disposition: {}".format(r.headers.get("Content-Disposition", "")))
        with open("pixelart_client_export/" + remote_artwork_metadata.get("FileName", "") + "-" + urllib.parse.quote_plus(
                remote_artwork_metadata["FileId"]) + (".png" if mimetype == "image/png" else ".gif"), 'wb') as file:
            # Write content to file
            async for chunk in r.aiter_bytes(chunk_size=8192):
                logging.info("Read chunk")
                if chunk:
                    file.write(chunk)

if __name__ == '__main__':
    #threading.Thread(target=asyncio.run, args=[test_meta_list_and_export()], daemon=True).start()
    app.run(debug=True)
