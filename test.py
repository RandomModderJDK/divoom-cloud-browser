import CloudAnimationBeanDecoder

# --- Divoom Cloud Auth Variables ---
DIV_USER_ID = 0
DIV_TOKEN = ""
DIV_LOGIN_EMAIL = ""
DIV_LOGIN_PASSWORD = ""

def main():

    CloudAnimationBeanDecoder.divoom_cloud_login("", "")
    art_list, total_pages = CloudAnimationBeanDecoder.fetch_cloud_gallery_list_v1()
    for i, artwork in enumerate(art_list):
        print(artwork)

if __name__ == '__main__':
    main()

