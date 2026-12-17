from fastapi import FastAPI, APIRouter , Depends , UploadFile ,status , Request
from fastapi.responses import JSONResponse
import os
from helpers.config import get_settings , Settings
from controllers import ProjectController, DataController , ProcessController
import aiofiles
from models import ResponseSignal
import logging
from .schemes.data import ProcessRequest
from models.ProjectModel import ProjectModel
from models.ChunkModel import ChunkModel
from models.db_schemes import DataChunk 
from models.AssetModel import AssetModel
from models.db_schemes import Asset
from models.enums.AssetTypeEnum import AssetTypeEnum
from controllers.NLPController import NLPController
from tasks.file_processing import process_project_files
from tasks.process_workflow import process_and_push_workflow


logger = logging.getLogger("uvicorn.error")

data_router = APIRouter(
    prefix = "/api/v1/data",
    tags =["V1","Data"]
    )

@data_router.post("/upload/{project_id}")
async def upload_data(request : Request ,file : UploadFile , project_id : int, app_config : Settings = Depends(get_settings)
                      ):

    project_model = await ProjectModel.create_instance (db_client= request.app.db_client)

    project = await project_model.get_project_or_insert_one(project_id= project_id)


    data_controller = DataController()
    is_valid , signal = data_controller.validate_upload_file(file=file)

    if not is_valid:
        return JSONResponse(
            status_code = status.HTTP_400_BAD_REQUEST,
            content = {
                "signal" : signal
            }
        )

    project_path = ProjectController().get_project_path(project_id=project_id)
    file_path , file_id = data_controller.genereate_unique_filepath(
        orig_file_name = file.filename,
        project_id = project_id
    )
    try :

        async with aiofiles.open(file_path,"wb") as f:
            while chunck := await  file.read(app_config.FILE_CHUNK_SIZE):
                await f.write(chunck)
    except Exception as e:
        logger.error(f"while uploading file {file.filename} for project {project_id} : {str(e)}")
        return JSONResponse(
            status_code = status.HTTP_500_INTERNAL_SERVER_ERROR,
            content = {
                "signal" : ResponseSignal.FILE_UPLOAD_FAILED.value
                # "error" : str(e)
            }
        )


    # Store Assets into the DB

    asset_model = await AssetModel.create_instance( db_client= request.app.db_client)

    asset_resource = Asset(
        asset_project_id = project.project_id,
        asset_type  = AssetTypeEnum.FILE.value,
        asset_name = file_id,
        asset_size = os.path.getsize(file_path),
    )

    asset_record = await asset_model.create_asset(asset = asset_resource)

    return JSONResponse(
        content = {
            "signal" : ResponseSignal.FILE_UPLOAD_SUCCESS.value,
            "file_id": str(asset_record.asset_id)     
        }
    )




@data_router.post("/process/{project_id}")

async def process_endpoint(request: Request , project_id : int , process_request : ProcessRequest):
    project_model = await ProjectModel.create_instance(db_client= request.app.db_client)
    project = await project_model.get_project_or_insert_one(project_id= project_id) 

    # file_id = process_request.file_id
    chunk_size= process_request.chunk_size
    overlap_size = process_request.overlap_size

    do_reset = process_request.do_reset

    task = process_project_files.delay(
        project_id =project_id,
        chunk_size = chunk_size,
        do_reset = do_reset,
        overlap_size =overlap_size,
        file_id = process_request.file_id
    )
    return JSONResponse(
        content={
            "signal": ResponseSignal.PROCESSING_SUCCESS.value,
            "task_id": task.id
        }
    )

@data_router.post("/process-and-push/{project_id}")
async def process_and_push_endpoint(request: Request, project_id: int, process_request: ProcessRequest):

    chunk_size = process_request.chunk_size
    overlap_size = process_request.overlap_size
    do_reset = process_request.do_reset

    workflow_task = process_and_push_workflow.delay(
        project_id=project_id,
        file_id=process_request.file_id,
        chunk_size=chunk_size,
        overlap_size=overlap_size,
        do_reset=do_reset,
    )

    return JSONResponse(
        content={
            "signal": ResponseSignal.PROCESS_AND_PUSH_WORKFLOW_READY.value,
            "workflow_task_id": workflow_task.id
        }
    )
    


    