from fastapi import FastAPI, APIRouter, UploadFile, File, HTTPException
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field, ConfigDict
from typing import List, Optional
import uuid
from datetime import datetime, timezone
import base64
from emergentintegrations.llm.chat import LlmChat, UserMessage, ImageContent

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

app = FastAPI()
api_router = APIRouter(prefix="/api")

DISEASE_CATEGORIES = [
    "dyed-lifted-polyps",
    "dyed-resection-margins",
    "normal-cecum",
    "polyps",
    "normal-pylorus",
    "normal-z-line",
    "esophagitis"
]

class Classification(BaseModel):
    model_config = ConfigDict(extra="ignore")
    
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    predicted_category: str
    confidence: str
    analysis: str
    image_name: str
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class ClassificationResponse(BaseModel):
    id: str
    predicted_category: str
    confidence: str
    analysis: str
    image_name: str
    timestamp: str

@api_router.get("/")
async def root():
    return {"message": "GI Tract Disease Classification API"}

@api_router.post("/classify", response_model=ClassificationResponse)
async def classify_image(file: UploadFile = File(...)):
    try:
        contents = await file.read()
        base64_image = base64.b64encode(contents).decode('utf-8')
        
        api_key = os.environ.get('EMERGENT_LLM_KEY')
        if not api_key:
            raise HTTPException(status_code=500, detail="API key not configured")
        
        prompt = f"""You are a medical AI assistant specialized in GI tract disease classification.
        
Analyze this endoscopic image and classify it into ONE of these categories:
{chr(10).join([f'- {cat}' for cat in DISEASE_CATEGORIES])}

Provide your response in this exact format:
CATEGORY: [exact category name from the list]
CONFIDENCE: [High/Medium/Low]
ANALYSIS: [2-3 sentences explaining key visual features that led to this classification]

Be precise and clinical in your analysis."""
        
        chat = LlmChat(
            api_key=api_key,
            session_id=f"classification_{uuid.uuid4()}",
            system_message="You are a medical image classification expert."
        ).with_model("openai", "gpt-5.2")
        
        image_content = ImageContent(image_base64=base64_image)
        user_message = UserMessage(
            text=prompt,
            file_contents=[image_content]
        )
        
        response = await chat.send_message(user_message)
        
        lines = response.strip().split('\n')
        category = ""
        confidence = ""
        analysis = ""
        
        for line in lines:
            if line.startswith("CATEGORY:"):
                category = line.replace("CATEGORY:", "").strip()
            elif line.startswith("CONFIDENCE:"):
                confidence = line.replace("CONFIDENCE:", "").strip()
            elif line.startswith("ANALYSIS:"):
                analysis = line.replace("ANALYSIS:", "").strip()
        
        if not category:
            category = "Unknown"
        if not confidence:
            confidence = "Medium"
        if not analysis:
            analysis = response[:200]
        
        classification = Classification(
            predicted_category=category,
            confidence=confidence,
            analysis=analysis,
            image_name=file.filename or "unknown.jpg"
        )
        
        doc = classification.model_dump()
        doc['timestamp'] = doc['timestamp'].isoformat()
        await db.classifications.insert_one(doc)
        
        return ClassificationResponse(
            id=classification.id,
            predicted_category=classification.predicted_category,
            confidence=classification.confidence,
            analysis=classification.analysis,
            image_name=classification.image_name,
            timestamp=doc['timestamp']
        )
        
    except Exception as e:
        logging.error(f"Classification error: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Classification failed: {str(e)}")

@api_router.get("/history", response_model=List[ClassificationResponse])
async def get_classification_history():
    try:
        classifications = await db.classifications.find({}, {"_id": 0}).sort("timestamp", -1).limit(50).to_list(50)
        
        return [
            ClassificationResponse(
                id=item['id'],
                predicted_category=item['predicted_category'],
                confidence=item['confidence'],
                analysis=item['analysis'],
                image_name=item['image_name'],
                timestamp=item['timestamp']
            )
            for item in classifications
        ]
    except Exception as e:
        logging.error(f"History retrieval error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@api_router.get("/categories")
async def get_categories():
    return {"categories": DISEASE_CATEGORIES}

app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()