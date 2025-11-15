from sqlalchemy.orm import Session, selectinload
from uuid import UUID, uuid4
from typing import Optional, List
from fastapi import HTTPException, UploadFile, BackgroundTasks
from pathlib import Path
import shutil
import random
import string
from datetime import datetime 

from app.models.customer_model import Customer, CustomerStatusEnum
from app.models.kyc_model import KYC, KYCDocumentTypeEnum, KYCStatusEnum
from app.models.user_model import User
from app.models.hub_agent import HubAgent
from app.utils.security_util import generate_random_password, hash_password, verify_password
from app.exceptions import UserValidationError
from app.schemas.customer_schema import CustomerUpdateRequest, CustomerStatusUpdateRequest

from app.services.email_service import EmailService 


class CustomerService:
    def __init__(self, db: Session):
        self.db = db
        self.email_service = EmailService()

    def _generate_unique_account_number(self, tenant_id: UUID) -> str:
        """
        Generates a unique, human-readable customer account number.
        Example: CUST-73A9B1
        """
        while True:
            short_code = ''.join(random.choices(string.ascii_uppercase + string.digits, k=6))
            account_num = f"CUST-{short_code}"
            
            existing = self.db.query(Customer).filter_by(
                tenant_id=tenant_id, account_number=account_num
            ).first()
            if not existing:
                return account_num

    def _save_file(self, file: UploadFile, customer_id: UUID, doc_type: str) -> str:
        """
        DANGER: This is a placeholder for file storage.
        In a real app, you MUST upload this to S3/Cloud Storage.
        """
        upload_dir = Path(f"static/uploads/customers/{customer_id}")
        upload_dir.mkdir(parents=True, exist_ok=True)
        
        file_ext = Path(file.filename).suffix
        file_name = f"{doc_type}_{uuid4()}{file_ext}"
        file_path = upload_dir / file_name
        
        with file_path.open("wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
            
        return str(file_path).replace("\\", "/") 

    def create_customer(
        self,
        background_tasks: BackgroundTasks, 
        tenant_id: UUID,
        added_by_agent: User,
        first_name: str,
        last_name: str,
        phone: str,
        nat_id_number: str,
        nat_id_front: UploadFile,
        nat_id_back: UploadFile,
        
        nat_id_issue_date: Optional[datetime] = None,
        nat_id_expiry_date: Optional[datetime] = None,
        
        email: Optional[str] = None,
        address: Optional[str] = None
    ) -> Customer:
        
        query_filter = [
            Customer.tenant_id == tenant_id,
            Customer.phone == phone
        ]
        if email:
            query_filter.append(Customer.email == email)
            
        existing = self.db.query(Customer).filter(*query_filter).first()
        if existing:
            raise UserValidationError("A customer with this email or phone number already exists.")

        agent_hub_link = self.db.query(HubAgent).filter(
            HubAgent.agent_id == added_by_agent.id
        ).first()
        if not agent_hub_link:
            raise UserValidationError("Agent is not assigned to a hub and cannot add customers.")

        plain_password = generate_random_password()
        hashed_pass = hash_password(plain_password)
        account_num = self._generate_unique_account_number(tenant_id)
        
        try:
            new_customer = Customer(
                tenant_id=tenant_id,
                account_number=account_num,
                first_name=first_name,
                last_name=last_name,
                email=email,
                phone=phone,
                password=hashed_pass,
                address=address,
                added_by_id=added_by_agent.id,
                hub_id=agent_hub_link.hub_id,
                status=CustomerStatusEnum.ACTIVE.value
            )
            self.db.add(new_customer)
            self.db.flush() 

            front_path = self._save_file(nat_id_front, new_customer.id, "national_id_front")
            back_path = self._save_file(nat_id_back, new_customer.id, "national_id_back")

            new_kyc = KYC(
                tenant_id=tenant_id,
                customer_id=new_customer.id,
                document_type=KYCDocumentTypeEnum.NATIONAL_ID.value,
                document_number=nat_id_number,
                
                issue_date=nat_id_issue_date,
                expiry_date=nat_id_expiry_date,
                
                document_image_front=front_path,
                document_image_back=back_path,
                verified=KYCStatusEnum.VERIFIED.value 
            )
            self.db.add(new_kyc)
            
            self.db.commit()
            
            if email:
                print(f"Adding email for {email} to background tasks.")
                background_tasks.add_task(
                    self.email_service.send_welcome_email,
                    to_email=email,
                    account_number=account_num,
                    password=plain_password
                )
            else:
                # TODO: Send credentials through SMS
                pass            
            self.db.refresh(new_customer)
            return new_customer

        except Exception as e:
            self.db.rollback()
            raise HTTPException(500, f"Failed to create customer: {e}")

    def get_customers(
        self,
        tenant_id: UUID,
        hub_id: Optional[UUID],
        agent_id: Optional[UUID]
    ) -> List[Customer]:
        
        query = (
            self.db.query(Customer)
            .filter(Customer.tenant_id == tenant_id)
            .options(
                selectinload(Customer.added_by),
                selectinload(Customer.hub),
                selectinload(Customer.kyc_docs)
            )
        )

        if hub_id:
            query = query.filter(Customer.hub_id == hub_id)
        
        if agent_id:
            query = query.filter(Customer.added_by_id == agent_id)

        return query.order_by(Customer.created_at.desc()).all()

    def update_customer_status(
        self, customer_id: UUID, tenant_id: UUID, data: CustomerStatusUpdateRequest
    ) -> Customer:
        
        customer = self.db.query(Customer).filter_by(id=customer_id, tenant_id=tenant_id).first()
        if not customer:
            raise HTTPException(404, "Customer not found")
        
        customer.status = data.status.value
        self.db.commit()
        self.db.refresh(customer)
        return customer

    def update_customer_details(
        self, customer_id: UUID, tenant_id: UUID, data: CustomerUpdateRequest
    ) -> Customer:
        
        customer = self.db.query(Customer).filter_by(id=customer_id, tenant_id=tenant_id).first()
        if not customer:
            raise HTTPException(404, "Customer not found")

        # Check for phone/email uniqueness if they are being changed
        if data.phone and data.phone != customer.phone:
            if self.db.query(Customer).filter(
                Customer.tenant_id == tenant_id, 
                Customer.phone == data.phone, 
                Customer.id != customer_id
            ).first():
                raise UserValidationError("This phone number is already in use.")
            customer.phone = data.phone
            
        if data.email and data.email != customer.email:
            if self.db.query(Customer).filter(
                Customer.tenant_id == tenant_id, 
                Customer.email == data.email, 
                Customer.id != customer_id
            ).first():
                raise UserValidationError("This email address is already in use.")
            customer.email = data.email
        
        if data.first_name is not None:
            customer.first_name = data.first_name
        if data.last_name is not None:
            customer.last_name = data.last_name
        if data.address is not None:
            customer.address = data.address
            
        self.db.commit()
        self.db.refresh(customer)
        return customer

    def add_kyc_document(
        self,
        customer_id: UUID,
        tenant_id: UUID,
        doc_type: KYCDocumentTypeEnum,
        doc_number: str,
        doc_front: UploadFile,
        issue_date: Optional[datetime] = None,
        expiry_date: Optional[datetime] = None,
        doc_back: Optional[UploadFile] = None
    ) -> KYC:
        
        customer = self.db.query(Customer).filter_by(id=customer_id, tenant_id=tenant_id).first()
        if not customer:
            raise HTTPException(404, "Customer not found")
        
        front_path = self._save_file(doc_front, customer_id, doc_type.value)
        back_path = self._save_file(doc_back, customer_id, f"{doc_type.value}_back") if doc_back else None

        new_kyc = KYC(
            tenant_id=tenant_id,
            customer_id=customer_id,
            document_type=doc_type.value,
            document_number=doc_number,
            issue_date=issue_date,
            expiry_date=expiry_date,
            
            document_image_front=front_path,
            document_image_back=back_path,
            verified=KYCStatusEnum.PENDING.value 
        )
        self.db.add(new_kyc)
        self.db.commit()
        self.db.refresh(new_kyc)
        return new_kyc

    def update_kyc_status(
        self, kyc_id: UUID, tenant_id: UUID, status: KYCStatusEnum
    ) -> KYC:
        kyc_doc = self.db.query(KYC).filter_by(id=kyc_id, tenant_id=tenant_id).first()
        if not kyc_doc:
            raise HTTPException(404, "KYC document not found")
        
        kyc_doc.verified = status.value
        self.db.commit()
        self.db.refresh(kyc_doc)
        return kyc_doc

    def customer_login(self, account_number: str, password: str) -> Customer:
        """
        Authenticates a customer by their account number.
        Returns the Customer object on success.
        """
        customer = self.db.query(Customer).filter(
            Customer.account_number == account_number
        ).first()

        if not customer:
            raise UserValidationError("Invalid account number or password.")
        
        if not verify_password(password, customer.password):
            raise UserValidationError("Invalid account number or password.")
            
        if customer.status != CustomerStatusEnum.ACTIVE:
            raise UserValidationError(f"Account is not active. Status: {customer.status.value}")

        return customer