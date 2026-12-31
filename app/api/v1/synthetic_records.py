from fastapi import APIRouter,HTTPException
router=APIRouter()
@router.get('/')
def disabled():raise HTTPException(410,'Synthetic record generation disabled')
