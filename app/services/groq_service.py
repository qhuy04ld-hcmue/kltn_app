from groq import Groq
import json
import re

client = Groq(
    api_key="GROQ_API_KEY"
)


def extract_keywords(text):

    prompt = f"""
Bạn là hệ thống trích xuất từ khóa cho tài liệu giáo dục.

Nhiệm vụ:
Trích xuất **10 từ khóa quan trọng nhất** đại diện cho nội dung bài học.

Quy tắc:
- Ưu tiên thuật ngữ kỹ thuật, khái niệm chính
- Không chọn từ chung chung như: "bài học", "học sinh", "ví dụ"
- Nếu có thuật ngữ tiếng Anh thì giữ nguyên
- Giữ đúng chính tả tiếng Việt
- Mỗi keyword tối đa 3 từ
- Không trùng lặp

Ví dụ tốt:
["Router","Switch","LAN","TCP/IP","Địa chỉ IP"]

Trả về DUY NHẤT JSON array.

Nội dung bài học:
{text}
"""

    res = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[{"role": "user", "content": prompt}],
        temperature=0,
        max_tokens=200
    )

    content = res.choices[0].message.content


    res = client.chat.completions.create(

        model="llama-3.3-70b-versatile",

        messages=[
            {"role": "user", "content": prompt}
        ],

        temperature=0
    )

    content = res.choices[0].message.content

    try:

        match = re.search(r"\[.*\]", content, re.S)

        if match:
            keywords = json.loads(match.group())
        else:
            keywords = []

    except:

        keywords = []

    return keywords[:10]

