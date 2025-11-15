from sqlalchemy.orm import Session
from uuid import UUID
from fastapi import HTTPException, UploadFile
from typing import Optional
import shutil
from pathlib import Path
import uuid as uuid_pkg

from app.models.branding_model import Branding
from app.schemas.branding_schema import BrandingUpdate

class BrandingService:
    def __init__(self, db: Session):
        self.db = db

    def _save_brand_file(self, tenant_id: UUID, file: UploadFile) -> str:
        """
        Saves a brand file (logo/favicon) to a public static path.
        """
        # Ensuring the base static/uploads directory exists
        base_upload_dir = Path("static/uploads")
        base_upload_dir.mkdir(parents=True, exist_ok=True)
        
        # Create a tenant-specific branding folder
        upload_dir = base_upload_dir / "branding" / str(tenant_id)
        upload_dir.mkdir(parents=True, exist_ok=True)
        
        file_ext = Path(file.filename).suffix
        file_name = f"{uuid_pkg.uuid4()}{file_ext}" # Unique filename
        file_path = upload_dir / file_name
        
        with file_path.open("wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
            
        # Return the web-accessible path
        return f"/static/uploads/branding/{tenant_id}/{file_name}"

    def get_branding(self, tenant_id: UUID) -> Branding:
        """
        Gets the tenant's branding.
        If one doesn't exist, it creates and returns a new, empty record.
        """
        branding = self.db.query(Branding).filter_by(tenant_id=tenant_id).first()
        
        if not branding:
            # Create one if it's the first time
            branding = Branding(tenant_id=tenant_id)
            self.db.add(branding)
            self.db.commit()
            self.db.refresh(branding)
            
        return branding

    def update_branding(
        self, 
        tenant_id: UUID, 
        updates: BrandingUpdate
    ) -> Branding:
        """
        Updates text-based branding details (colors).
        """
        branding = self.get_branding(tenant_id) # Get-or-create
        
        # Update the fields from the schema
        update_data = updates.model_dump(exclude_unset=True)
        for key, value in update_data.items():
            setattr(branding, key, value)
            
        self.db.add(branding) 
        self.db.commit()
        self.db.refresh(branding)
        return branding

    def upload_branding_file(
        self,
        tenant_id: UUID,
        file_type: str, # "logo" or "favicon"
        file: UploadFile
    ) -> Branding:
        """
        Uploads and saves a logo or favicon file.
        """
        branding = self.get_branding(tenant_id) 
        
        # Save the file and get its URL
        file_url = self._save_brand_file(tenant_id, file)
        
        if file_type == "logo":
            branding.logo_url = file_url
        elif file_type == "favicon":
            branding.favicon_url = file_url
        else:
            raise HTTPException(400, "Invalid file_type. Must be 'logo' or 'favicon'.")
            
        self.db.add(branding) 
        self.db.commit()
        self.db.refresh(branding)
        return branding