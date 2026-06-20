# api/routers/equipment.py
from fastapi import APIRouter, Depends, HTTPException

from db.mongo import get_mongo_db
from models.mongo import Equipment, EquipmentUpdate

# This groups all these endpoints under the /equipment URL
router = APIRouter(prefix="/equipment", tags=["Equipment"])


@router.get("/{asset_id}")
async def get_equipment(asset_id: str, mongo_db=Depends(get_mongo_db)):
    # because mongo default id is _id and we have our own id,
    # to avoid confusion, we will not return the _id field in the response
    equipment_doc = await mongo_db["equipment"].find_one({"asset_id": asset_id}, {"_id": 0})
    
    if not equipment_doc:
        raise HTTPException(
            status_code=404, 
            detail=f"Equipment {asset_id} not found"
        )
        
    return equipment_doc

@router.post("/")
async def add_equipment(equipment: Equipment, mongo_db=Depends(get_mongo_db)):
    # Check if equipment with the same asset_id already exists
    existing_equipment = await mongo_db["equipment"].find_one({"asset_id": equipment.asset_id}, {"_id": 0})
    if existing_equipment:
        raise HTTPException(
            status_code=400, 
            detail=f"Equipment with asset_id {equipment.asset_id} already exists"
        )
    
    # Insert the new equipment document into the collection
    await mongo_db["equipment"].insert_one(equipment.model_dump())

    return {"status": "success", "message": f"Equipment {equipment.asset_id} added successfully"}


@router.patch("/{asset_id}")
async def update_equipment(asset_id: str, equipment_update: EquipmentUpdate, mongo_db=Depends(get_mongo_db)):
    update_data = equipment_update.model_dump(exclude_unset=True) 

    if not update_data:
        raise HTTPException(
            status_code=400, 
            detail="No valid fields provided for update"
        )
    
    result = await mongo_db["equipment"].update_one({"asset_id": asset_id}, {"$set": update_data})
    
    if result.matched_count == 0:
        raise HTTPException(
            status_code=404, 
            detail=f"Equipment {asset_id} not found"
        )
                                                                    
    return {"status": "success", "message": f"Equipment {asset_id} updated successfully"}