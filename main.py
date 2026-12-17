from fastapi import FastAPI, Depends, HTTPException,File,UploadFile
from huggingface_hub import snapshot_download
from sentence_transformers import SentenceTransformer
from pydantic import BaseModel
from fastapi.middleware.cors import CORSMiddleware
from transformers import CLIPModel, CLIPProcessor
from PIL import Image
import torch,io
from typing import List
import os


IS_PROD = os.getenv("ENV") == "production"

app  = FastAPI(
title="Embedding API",
    description="API for generating embeddings using Sentence Transformers and CLIP models.",
    version="1.0.0",
    docs_url=None if IS_PROD else "/docs",
    redoc_url=None if IS_PROD else "/redoc",
    openapi_url=None if IS_PROD else "/openapi.json",
)
# Allow requests from your frontend
origins = [
#        Add your frontend URL here, for example:
        "http://localhost:3000",
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,  # or ["*"] to allow all origins (less secure)
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


class ProductData(BaseModel):
    whatToEmbed: str
@app.on_event('startup')
def load_model():
        global model,ImageModel,processor
        model = SentenceTransformer("Model")
        ImageModel = CLIPModel.from_pretrained("ImageModel")
        processor = CLIPProcessor.from_pretrained("ImageModel")

def authenticate_user(token: str):
    
    if token != "your_secret_token":
        raise HTTPException(status_code=401, detail="Unauthorized")

@app.post("/embed/text")
async def add_embeddings(data:ProductData):
        authenticate_user("your_secret_token")
        searchData = data.whatToEmbed
        embeddings = model.encode(searchData)
        return {"success":True,"status":200,"embeddings": embeddings.tolist()}

@app.post('/embed/image')
async def embedImage(files: List[UploadFile] = File(...)):
    embeddings_list = []

    for file in files:
        contents = await file.read()
        image = Image.open(io.BytesIO(contents)).convert("RGB")
        inputs = processor(images=image, return_tensors="pt")

        with torch.no_grad():
            out = ImageModel.get_image_features(**inputs)

            # Newer transformers returns a ModelOutput; older returns a tensor
            if not isinstance(out, torch.Tensor):
                out = out.pooler_output

            out = out / out.norm(p=2, dim=-1, keepdim=True)

        embeddings_list.append(out.squeeze(0).tolist())

    return {"success": True, "status": 200, "embeddings": embeddings_list}