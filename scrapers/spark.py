import requests

# Spark 手机套餐页面的网址
url = "https://www.spark.co.nz/shop/mobile/plans/"

# 假装自己是浏览器,有些网站会拒绝没有这个标识的访问
headers = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"
}

# 去访问这个网址,把网页下载下来
response = requests.get(url, headers=headers)

# 打印出「状态码」,看看访问成不成功
print("状态码:", response.status_code)

# 打印网页内容的前 500 个字,看看抓到了什么
print(response.text[:500])