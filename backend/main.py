from fastapi import FastAPI, File, UploadFile, Form
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from rembg import remove
from PIL import Image
import io
import os
import uuid

app = FastAPI()

# 配置 CORS，允许前端跨域
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 确保必要的目录存在
os.makedirs("uploads", exist_ok=True)
os.makedirs("results", exist_ok=True)

def hex_to_rgb(hex_color: str) -> tuple:
    """将十六进制颜色转换为 RGB 元组"""
    hex_color = hex_color.lstrip('#')
    return tuple(int(hex_color[i:i+2], 16) for i in (0, 2, 4))

@app.post("/api/process")
async def process_image(
    file: UploadFile = File(...),
    color: str = Form(...)  # 格式如 #FF0000
):
    # 1. 读取上传的图像
    contents = await file.read()
    input_image = Image.open(io.BytesIO(contents)).convert("RGBA")

    # 2. 使用 rembg 移除背景 (核心抠图步骤)
    output_image = remove(input_image)

    # 3. 创建一个新的目标底色的图片背景
    bg_color = hex_to_rgb(color)
    background = Image.new("RGBA", output_image.size, bg_color + (255,))

    # 4. 将抠好的透明人像合成到底色背景上
    final_image = Image.alpha_composite(background, output_image).convert("RGB")

    # 5. 生成唯一的文件名并保存结果
    filename = f"{uuid.uuid4()}.jpg"
    filepath = os.path.join("results", filename)
    final_image.save(filepath, "JPEG", quality=95)

    # 6. 返回结果图片的访问 URL
    return {"url": f"/results/{filename}"}

# 挂载静态文件目录，提供前端页面和结果图片的访问
app.mount("/results", StaticFiles(directory="results"), name="results")
app.mount("/", StaticFiles(directory="static", html=True), name="static")
