import bcrypt
import sys
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

# --- Import application components ---
try:
    from app.db.session import SessionLocal, engine
    from app.config.config import settings
    from app.models.base_model import Base
    from app.models.user_model import User, StatusEnum
    from app.models.role_model import Role
    from app.models.permission_model import Permission
except ImportError as e:
    print("❌ Error: Could not import app modules. Make sure you run this script from the project root.")
    print(f"Details: {e}")
    sys.exit(1)


# --- Super admin credentials from environment ---
try:
    SUPER_ADMIN_EMAIL = settings.SMTP_FROM_EMAIL
    SUPER_ADMIN_PASSWORD = settings.SUPER_ADMIN_PASSWORD
    if not SUPER_ADMIN_EMAIL:
        raise ValueError("SMTP_FROM_EMAIL must be set in your .env file for the super admin email.")
except ValueError as e:
    print(f"Configuration Error: {e}")
    sys.exit(1)


# --- 1. Define Permissions ---
PERMISSIONS_LIST = {
    # Tenant Management
    "tenant:create": "Create Tenants",
    "tenant:read": "View Tenants",
    "tenant:update": "Update Tenants",
    "tenant:deactivate": "Deactivate Tenants",

    # User Management
    "user:create": "Create Users",
    "user:read": "View Users",
    "user:update": "Update Users",
    "user:deactivate": "Deactivate Users",

    # Role Management
    "role:create": "Create Roles",
    "role:read": "View Roles",
    "role:update": "Update Roles & Assign Permissions",
    "role:delete": "Delete Roles",

    # Permission Management
    "permission:create": "Create Permissions",
    "permission:read": "View Permissions",
    "permission:update": "Update Permissions",
    "permission:delete": "Delete Permissions",

    # Product & Inventory Management
    "product:create": "Create Products",
    "product:read": "View Products",
    "product:update": "Update Products",

    "inventory:move": "Move Inventory",
    "inventory:read": "View Inventory",

    # Customer & Sales Management
    "customer:create": "Create Customers",
    "customer:read": "View Customers",
    "customer:update": "Update Customers",
    "customer:deactivate": "Deactivate Customers",

    "sale:create": "Create Sales",
    "sale:read": "View Sales",

    "transaction:create": "Record Transactions",
}


# --- 2. Define Roles and their Permissions ---
ROLES_PERMISSIONS = {
    # --- SUPER ADMIN ---
    # Full access to everything, including role & permission management
    "super_admin": list(PERMISSIONS_LIST.keys()),

    # --- ADMIN ---
    # Same as super_admin but cannot modify roles or permissions
    "admin": [
        perm for perm in PERMISSIONS_LIST.keys()
        if not (perm.startswith("role:") and perm != "role:read")
        and not (perm.startswith("permission:") and perm != "permission:read")
    ],

    # --- TENANT SUPER ADMIN ---
    # Full control within tenant scope (no system-level tenant management)
    "tenant_super_admin": [
        "user:create", "user:read", "user:update", "user:deactivate",
        "role:read",  # Can only view roles within tenant
        "product:create", "product:read", "product:update",
        "inventory:move", "inventory:read",
        "customer:create", "customer:read", "customer:update", "customer:deactivate",
        "sale:create", "sale:read",
        "transaction:create",
    ],

    # --- TENANT ADMIN ---
    # Limited to managing users and sales within a tenant
    "tenant_admin": [
        "user:create", "user:read", "user:update",
        "product:read", "inventory:read",
        "customer:read", "sale:read",
    ],

    # --- AGENT ---
    # Field-level operations only
    "agent": [
        "inventory:read",
        "customer:create", "customer:read", "customer:update",
        "sale:create", "sale:read",
        "transaction:create",
    ],
}


# --- 3. Utility: Reset DB ---
def reset_database():
    """Drops and recreates the public schema and all tables."""
    print("🔄 Resetting database (dropping schema with CASCADE)...")
    try:
        with engine.connect() as conn:
            conn.execute(text("DROP SCHEMA IF EXISTS public CASCADE;"))
            conn.execute(text("CREATE SCHEMA public;"))
            conn.commit()

        print("✅ Schema recreated successfully. Creating tables...")
        Base.metadata.create_all(bind=engine)
        print("✅ Tables created successfully.")
    except Exception as e:
        print(f"❌ Database reset failed: {e}")
        sys.exit(1)


# --- 4. Utility: Seed Default Data ---
def seed_data():
    """Seeds permissions, roles, and a default super admin user."""
    db = SessionLocal()
    try:
        print("\n🚀 Seeding permissions...")
        all_permissions = {}
        for code, name in PERMISSIONS_LIST.items():
            permission = Permission(code=code, name=name)
            db.add(permission)
            all_permissions[code] = permission
        db.commit()
        print(f"✅ {len(all_permissions)} permissions added.")

        print("\n🔐 Seeding roles...")
        for role_name, permission_codes in ROLES_PERMISSIONS.items():
            role = Role(name=role_name)
            db.add(role)
            db.flush()  # Get role.id early

            for code in permission_codes:
                if code in all_permissions:
                    role.permissions.append(all_permissions[code])
            print(f"  - Role '{role_name}' seeded with {len(permission_codes)} permissions.")

        db.commit()

        print("\n👑 Seeding super admin user...")
        super_admin_role = db.query(Role).filter(Role.name == "super_admin").first()
        if not super_admin_role:
            raise ValueError("Super admin role not found after seeding.")

        hashed_password = bcrypt.hashpw(
            SUPER_ADMIN_PASSWORD.encode("utf-8"),
            bcrypt.gensalt(rounds=settings.BCRYPT_ROUNDS),
        )

        super_admin_user = User(
            first_name="DIGIE",
            last_name="Admin",
            email=SUPER_ADMIN_EMAIL,
            password=hashed_password.decode("utf-8"),
            role_id=super_admin_role.id,
            status=StatusEnum.ACTIVE,
        )

        db.add(super_admin_user)
        db.commit()

        print(f"✅ Super admin '{SUPER_ADMIN_EMAIL}' created successfully.")
        print("\n🎉 Database seeding complete!\n")

    except IntegrityError as e:
        print(f"⚠️ Integrity Error (possible duplicates): {e}")
        db.rollback()
    except Exception as e:
        print(f"❌ Unexpected error during seeding: {e}")
        db.rollback()
    finally:
        db.close()


# --- 5. Run reset and seed ---
if __name__ == "__main__":
    reset_database()
    seed_data()
