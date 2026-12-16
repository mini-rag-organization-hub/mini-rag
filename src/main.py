from fastapi import FastAPI, APIRouter 
# from dotenv import load_dotenv
# load_dotenv(".env")
from routes import base
from routes import data
from routes import nlp
# from motor.motor_asyncio import AsyncIOMotorClient
from helpers.config import get_settings  
from stores.llm.LLMProviderFactory import LLMProviderFactory
from stores.vectordb.VectorDBProviderFactory import VectorDBProviderFactory
from stores.llm.templates.template_parser import TemplateParser
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker

from utils.metrics import setup_metrics




app = FastAPI()
# from contextlib import asynccontextmanager

setup_metrics(app)


# @asynccontextmanager
# async def lifespan(app: FastAPI):
#     # ---- Startup logic (runs before "yield") ----
#     settings = get_settings()
#     app.mongo_conn = AsyncIOMotorClient(settings.MONGODB_URL)
#     app.mongo_client = app.mongo_conn[settings.MONGODB_DATABASE]

#     yield  # <-- app runs while paused here

#     # ---- Shutdown logic (runs after "yield") ----
#     app.mongo_conn.close()

# app = FastAPI(lifespan=lifespan)



async def startup_span():
    settings =get_settings()
    postgres_conn = f"postgresql+asyncpg://{settings.POSTGRES_USERNAME}:{settings.POSTGRES_PASSWORD}@{settings.POSTGRES_HOST}:{settings.POSTGRES_PORT}/{settings.POSTGRES_MAIN_DATABASE}"
    app.db_engine = create_async_engine(postgres_conn)
    # app.mongo_conn = AsyncIOMotorClient(settings.MONGODB_URL)
    app.db_client = sessionmaker(
        app.db_engine , class_=AsyncSession , expire_on_commit=False
    )

    llm_provider_factory = LLMProviderFactory(config=settings)
    vectordb_provider_factory = VectorDBProviderFactory(config = settings,db_client = app.db_client )
    app.generation_client = llm_provider_factory.create(provider=settings.GENERATION_BACKEND)
    app.generation_client.set_generation_model(model_id=settings.GENERATION_MODEL_ID)

    app.embedding_client = llm_provider_factory.create(provider=settings.EMBEDDING_BACKEND)
    app.embedding_client.set_embeding_model(model_id=settings.EMBEDDING_MODEL_ID , 
                                            embedding_size=settings.EMBEDDING_MODEL_SIZE)

    app.vectordb_client = vectordb_provider_factory.create(provider=settings.VECTOR_DB_BACKEND)
    await app.vectordb_client.connect()
    app.template_parser = TemplateParser(
        language = settings.PRIMARY_LANGUAGE,
        default_language = settings.DEFAULT_LANGUAGE
    )


async def shutdown_span():
    # app.mongo_conn.close()
    app.db_engine.dispose()
    await app.vectordb_client.disconnect()


app.on_event("startup")(startup_span)
app.on_event("shutdown")(shutdown_span)

app.include_router(base.router)
app.include_router(data.data_router)
app.include_router(nlp.nlp_router)
