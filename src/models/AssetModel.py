from .BaseDataModel import BaseDataModel
from .db_schemes import Asset
from .enums.DataBaseEnum import DataBaseEnum
from bson import ObjectId
from sqlalchemy.future import select

class AssetModel(BaseDataModel):
    def __init__(self, db_client : object):
        super().__init__(db_client= db_client)
        self.db_client = db_client

    @classmethod
    async def create_instance(cls, db_client : object):
        instance = cls(db_client)
        return instance



    async def create_asset(self, asset : Asset):
        async with self.db_client() as session:
            async with session.begin():
                session.add(asset)
            await session.commit()
            await session.refresh(asset)
        return asset
        # result = await self.collection.insert_one(asset.dict(by_alias= True, exclude_unset=True))
        # asset.asset_id = result.inserted_id

        # return asset

    async def get_all_project_assets(self , asset_project_id : str , asset_type : str):
        async with self.db_client() as session:
            query = select(Asset).where(
                Asset.asset_project_id == asset_project_id,
                Asset.asset_type == asset_type
            )
            result = await session.execute(query)
            records = result.scalars().all()
        return records

        # records = await self.collection.find({
        #     "asset_project_id" : ObjectId(asset_project_id) if isinstance(asset_project_id,str) else asset_project_id,
        #     "asset_type" : asset_type 
        #     }).to_list(length = None )

        # return [
        #     Asset(**record)
        #     for record in records
        # ]

    async def get_asset_record (self, asset_project_id : str , asset_name : str) :

        async with self.db_client() as session:
            query = select(Asset).where(
                Asset.asset_project_id == asset_project_id,
                Asset.asset_name == asset_name
            )
            result = await session.execute(query)
            record = result.scalar_one_or_none()
        return record

    
        # record = await self.collection.find_one({
        #     "asset_project_id" : ObjectId(asset_project_id) if isinstance(asset_project_id,str) else asset_project_id,
        #     "asset_name" : asset_name

        # })

        # if record :
        #     return Asset(**record)

        # else:
        #     return None


