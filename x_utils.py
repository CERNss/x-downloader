import json
import os
import time

CRITICAL_COOKIES = {"auth_token", "kdt", "twid", "ct0", "__cf_bm"}

def is_session_valid(filepath: str) -> bool:
    file_dir = os.path.dirname(filepath)
    if not os.path.exists(file_dir):
        os.makedirs(file_dir)

    try:
        with open(filepath, 'r') as f:
            data = json.load(f)
    except (json.JSONDecodeError, IOError) as e:
        print(f"[Verification Failed] Reason: File read or parsing failed. Error: {e}")
        return False

        # 2. 检查 'cookies' 键是否存在且不为空
    if 'cookies' not in data or not data['cookies']:
        print("[Verification Failed] Reason: The file is missing the ‘cookies’ content.")
        return False

        # 3. 将 Cookie 列表转换为字典以便快速查找
    cookies_dict = {cookie['name']: cookie for cookie in data['cookies']}

    # 4. 检查所有关键 Cookie 是否都存在
    if not CRITICAL_COOKIES.issubset(cookies_dict.keys()):
        missing = CRITICAL_COOKIES - cookies_dict.keys()
        print(f"[Authentication Failed] Reason: Missing critical cookie: {', '.join(missing)}")
        return False

    # 5. 检查关键 Cookie 是否过期
    current_time = time.time()
    for name in CRITICAL_COOKIES:
        cookie = cookies_dict[name]
        # expires 值为 -1 表示是会话 Cookie，我们认为它在文件存在时有效
        if 'expires' in cookie and cookie['expires'] != -1 and current_time > cookie['expires']:
            print(f"[Authentication Failed] Reason: The critical cookie ‘{name}’ has expired.")
            return False

    return True