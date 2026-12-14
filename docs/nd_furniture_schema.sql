-- ND Furniture Platform - Database Schema SQL DDL

-- === accounts 0001_initial ===
BEGIN;
--
-- Create model User
--
CREATE TABLE "accounts_user" ("id" integer NOT NULL PRIMARY KEY AUTOINCREMENT, "password" varchar(128) NOT NULL, "last_login" datetime NULL, "is_superuser" bool NOT NULL, "email" varchar(254) NOT NULL UNIQUE, "full_name" varchar(150) NOT NULL, "phone" varchar(30) NOT NULL, "role" varchar(20) NOT NULL, "is_active" bool NOT NULL, "is_staff" bool NOT NULL, "date_joined" datetime NOT NULL);
CREATE TABLE "accounts_user_groups" ("id" integer NOT NULL PRIMARY KEY AUTOINCREMENT, "user_id" bigint NOT NULL REFERENCES "accounts_user" ("id") DEFERRABLE INITIALLY DEFERRED, "group_id" integer NOT NULL REFERENCES "auth_group" ("id") DEFERRABLE INITIALLY DEFERRED);
CREATE TABLE "accounts_user_user_permissions" ("id" integer NOT NULL PRIMARY KEY AUTOINCREMENT, "user_id" bigint NOT NULL REFERENCES "accounts_user" ("id") DEFERRABLE INITIALLY DEFERRED, "permission_id" integer NOT NULL REFERENCES "auth_permission" ("id") DEFERRABLE INITIALLY DEFERRED);
--
-- Create model CustomerAddress
--
CREATE TABLE "accounts_customeraddress" ("id" integer NOT NULL PRIMARY KEY AUTOINCREMENT, "label" varchar(60) NOT NULL, "recipient_name" varchar(150) NOT NULL, "phone" varchar(30) NOT NULL, "city" varchar(100) NOT NULL, "sub_city" varchar(100) NOT NULL, "address_line" varchar(255) NOT NULL, "notes" text NOT NULL, "is_default" bool NOT NULL, "created_at" datetime NOT NULL, "user_id" bigint NOT NULL REFERENCES "accounts_user" ("id") DEFERRABLE INITIALLY DEFERRED);
CREATE UNIQUE INDEX "accounts_user_groups_user_id_group_id_59c0b32f_uniq" ON "accounts_user_groups" ("user_id", "group_id");
CREATE INDEX "accounts_user_groups_user_id_52b62117" ON "accounts_user_groups" ("user_id");
CREATE INDEX "accounts_user_groups_group_id_bd11a704" ON "accounts_user_groups" ("group_id");
CREATE UNIQUE INDEX "accounts_user_user_permissions_user_id_permission_id_2ab516c2_uniq" ON "accounts_user_user_permissions" ("user_id", "permission_id");
CREATE INDEX "accounts_user_user_permissions_user_id_e4f0a161" ON "accounts_user_user_permissions" ("user_id");
CREATE INDEX "accounts_user_user_permissions_permission_id_113bb443" ON "accounts_user_user_permissions" ("permission_id");
CREATE INDEX "accounts_customeraddress_user_id_09d750f6" ON "accounts_customeraddress" ("user_id");
COMMIT;

-- === accounts 0002_alter_user_role ===
BEGIN;
--
-- Alter field role on user
--
-- (no-op)
COMMIT;

-- === catalog 0001_initial ===
BEGIN;
--
-- Create model Category
--
CREATE TABLE "catalog_category" ("id" integer NOT NULL PRIMARY KEY AUTOINCREMENT, "name" varchar(120) NOT NULL, "description" text NOT NULL, "image" varchar(100) NULL, "slug" varchar(140) NOT NULL UNIQUE, "is_active" bool NOT NULL, "created_at" datetime NOT NULL, "parent_category_id" bigint NULL REFERENCES "catalog_category" ("id") DEFERRABLE INITIALLY DEFERRED);
--
-- Create model Product
--
CREATE TABLE "catalog_product" ("id" integer NOT NULL PRIMARY KEY AUTOINCREMENT, "name" varchar(200) NOT NULL, "description" text NOT NULL, "slug" varchar(220) NOT NULL UNIQUE, "product_code" varchar(60) NOT NULL UNIQUE, "sales_type" varchar(20) NOT NULL, "is_active" bool NOT NULL, "is_featured" bool NOT NULL, "created_at" datetime NOT NULL, "updated_at" datetime NOT NULL, "category_id" bigint NOT NULL REFERENCES "catalog_category" ("id") DEFERRABLE INITIALLY DEFERRED);
--
-- Create model ProductAttribute
--
CREATE TABLE "catalog_productattribute" ("id" integer NOT NULL PRIMARY KEY AUTOINCREMENT, "name" varchar(80) NOT NULL, "is_required" bool NOT NULL, "product_id" bigint NOT NULL REFERENCES "catalog_product" ("id") DEFERRABLE INITIALLY DEFERRED);
--
-- Create model AttributeValue
--
CREATE TABLE "catalog_attributevalue" ("id" integer NOT NULL PRIMARY KEY AUTOINCREMENT, "value" varchar(80) NOT NULL, "attribute_id" bigint NOT NULL REFERENCES "catalog_productattribute" ("id") DEFERRABLE INITIALLY DEFERRED);
--
-- Create model ProductVariant
--
CREATE TABLE "catalog_productvariant" ("id" integer NOT NULL PRIMARY KEY AUTOINCREMENT, "sku" varchar(80) NOT NULL UNIQUE, "selling_price" decimal NOT NULL, "is_active" bool NOT NULL, "created_at" datetime NOT NULL, "updated_at" datetime NOT NULL, "product_id" bigint NOT NULL REFERENCES "catalog_product" ("id") DEFERRABLE INITIALLY DEFERRED);
--
-- Create model ProductImage
--
CREATE TABLE "catalog_productimage" ("id" integer NOT NULL PRIMARY KEY AUTOINCREMENT, "image" varchar(100) NOT NULL, "is_primary" bool NOT NULL, "display_order" integer unsigned NOT NULL CHECK ("display_order" >= 0), "product_id" bigint NOT NULL REFERENCES "catalog_product" ("id") DEFERRABLE INITIALLY DEFERRED, "variant_id" bigint NULL REFERENCES "catalog_productvariant" ("id") DEFERRABLE INITIALLY DEFERRED);
--
-- Create model VariantAttributeValue
--
CREATE TABLE "catalog_variantattributevalue" ("id" integer NOT NULL PRIMARY KEY AUTOINCREMENT, "attribute_value_id" bigint NOT NULL REFERENCES "catalog_attributevalue" ("id") DEFERRABLE INITIALLY DEFERRED, "variant_id" bigint NOT NULL REFERENCES "catalog_productvariant" ("id") DEFERRABLE INITIALLY DEFERRED);
--
-- Create constraint uniq_category_name_per_parent on model category
--
CREATE TABLE "new__catalog_category" ("id" integer NOT NULL PRIMARY KEY AUTOINCREMENT, "name" varchar(120) NOT NULL, "description" text NOT NULL, "image" varchar(100) NULL, "slug" varchar(140) NOT NULL UNIQUE, "is_active" bool NOT NULL, "created_at" datetime NOT NULL, "parent_category_id" bigint NULL REFERENCES "catalog_category" ("id") DEFERRABLE INITIALLY DEFERRED, CONSTRAINT "uniq_category_name_per_parent" UNIQUE ("parent_category_id", "name"));
INSERT INTO "new__catalog_category" ("id", "name", "description", "image", "slug", "is_active", "created_at", "parent_category_id") SELECT "id", "name", "description", "image", "slug", "is_active", "created_at", "parent_category_id" FROM "catalog_category";
DROP TABLE "catalog_category";
ALTER TABLE "new__catalog_category" RENAME TO "catalog_category";
CREATE INDEX "catalog_product_category_id_35bf920b" ON "catalog_product" ("category_id");
CREATE INDEX "catalog_productattribute_product_id_7ea24d8b" ON "catalog_productattribute" ("product_id");
CREATE INDEX "catalog_attributevalue_attribute_id_cb89e56d" ON "catalog_attributevalue" ("attribute_id");
CREATE INDEX "catalog_productvariant_product_id_422f9d19" ON "catalog_productvariant" ("product_id");
CREATE INDEX "catalog_productimage_product_id_1f42dd8c" ON "catalog_productimage" ("product_id");
CREATE INDEX "catalog_productimage_variant_id_a898ff0d" ON "catalog_productimage" ("variant_id");
CREATE INDEX "catalog_variantattributevalue_attribute_value_id_78ae04f4" ON "catalog_variantattributevalue" ("attribute_value_id");
CREATE INDEX "catalog_variantattributevalue_variant_id_d43f260f" ON "catalog_variantattributevalue" ("variant_id");
CREATE INDEX "catalog_category_parent_category_id_2d47dea3" ON "catalog_category" ("parent_category_id");
--
-- Create constraint uniq_attribute_per_product on model productattribute
--
CREATE TABLE "new__catalog_productattribute" ("id" integer NOT NULL PRIMARY KEY AUTOINCREMENT, "name" varchar(80) NOT NULL, "is_required" bool NOT NULL, "product_id" bigint NOT NULL REFERENCES "catalog_product" ("id") DEFERRABLE INITIALLY DEFERRED, CONSTRAINT "uniq_attribute_per_product" UNIQUE ("product_id", "name"));
INSERT INTO "new__catalog_productattribute" ("id", "name", "is_required", "product_id") SELECT "id", "name", "is_required", "product_id" FROM "catalog_productattribute";
DROP TABLE "catalog_productattribute";
ALTER TABLE "new__catalog_productattribute" RENAME TO "catalog_productattribute";
CREATE INDEX "catalog_productattribute_product_id_7ea24d8b" ON "catalog_productattribute" ("product_id");
--
-- Create constraint uniq_value_per_attribute on model attributevalue
--
CREATE TABLE "new__catalog_attributevalue" ("id" integer NOT NULL PRIMARY KEY AUTOINCREMENT, "value" varchar(80) NOT NULL, "attribute_id" bigint NOT NULL REFERENCES "catalog_productattribute" ("id") DEFERRABLE INITIALLY DEFERRED, CONSTRAINT "uniq_value_per_attribute" UNIQUE ("attribute_id", "value"));
INSERT INTO "new__catalog_attributevalue" ("id", "value", "attribute_id") SELECT "id", "value", "attribute_id" FROM "catalog_attributevalue";
DROP TABLE "catalog_attributevalue";
ALTER TABLE "new__catalog_attributevalue" RENAME TO "catalog_attributevalue";
CREATE INDEX "catalog_attributevalue_attribute_id_cb89e56d" ON "catalog_attributevalue" ("attribute_id");
--
-- Create constraint chk_variant_price_non_negative on model productvariant
--
CREATE TABLE "new__catalog_productvariant" ("id" integer NOT NULL PRIMARY KEY AUTOINCREMENT, "sku" varchar(80) NOT NULL UNIQUE, "selling_price" decimal NOT NULL, "is_active" bool NOT NULL, "created_at" datetime NOT NULL, "updated_at" datetime NOT NULL, "product_id" bigint NOT NULL REFERENCES "catalog_product" ("id") DEFERRABLE INITIALLY DEFERRED, CONSTRAINT "chk_variant_price_non_negative" CHECK ("selling_price" >= '0.00'));
INSERT INTO "new__catalog_productvariant" ("id", "sku", "selling_price", "is_active", "created_at", "updated_at", "product_id") SELECT "id", "sku", "selling_price", "is_active", "created_at", "updated_at", "product_id" FROM "catalog_productvariant";
DROP TABLE "catalog_productvariant";
ALTER TABLE "new__catalog_productvariant" RENAME TO "catalog_productvariant";
CREATE INDEX "catalog_productvariant_product_id_422f9d19" ON "catalog_productvariant" ("product_id");
--
-- Create constraint uniq_variant_attribute_value on model variantattributevalue
--
CREATE TABLE "new__catalog_variantattributevalue" ("id" integer NOT NULL PRIMARY KEY AUTOINCREMENT, "attribute_value_id" bigint NOT NULL REFERENCES "catalog_attributevalue" ("id") DEFERRABLE INITIALLY DEFERRED, "variant_id" bigint NOT NULL REFERENCES "catalog_productvariant" ("id") DEFERRABLE INITIALLY DEFERRED, CONSTRAINT "uniq_variant_attribute_value" UNIQUE ("variant_id", "attribute_value_id"));
INSERT INTO "new__catalog_variantattributevalue" ("id", "attribute_value_id", "variant_id") SELECT "id", "attribute_value_id", "variant_id" FROM "catalog_variantattributevalue";
DROP TABLE "catalog_variantattributevalue";
ALTER TABLE "new__catalog_variantattributevalue" RENAME TO "catalog_variantattributevalue";
CREATE INDEX "catalog_variantattributevalue_attribute_value_id_78ae04f4" ON "catalog_variantattributevalue" ("attribute_value_id");
CREATE INDEX "catalog_variantattributevalue_variant_id_d43f260f" ON "catalog_variantattributevalue" ("variant_id");
COMMIT;

-- === catalog 0002_productvariant_depth_productvariant_height_and_more ===
BEGIN;
--
-- Add field depth to productvariant
--
ALTER TABLE "catalog_productvariant" ADD COLUMN "depth" decimal NULL;
--
-- Add field height to productvariant
--
ALTER TABLE "catalog_productvariant" ADD COLUMN "height" decimal NULL;
--
-- Add field width to productvariant
--
ALTER TABLE "catalog_productvariant" ADD COLUMN "width" decimal NULL;
COMMIT;

-- === inventory 0001_initial ===
BEGIN;
--
-- Create model StockMovement
--
CREATE TABLE "inventory_stockmovement" ("id" integer NOT NULL PRIMARY KEY AUTOINCREMENT, "movement_type" varchar(20) NOT NULL, "quantity" integer NOT NULL, "unit_cost" decimal NULL, "reference" varchar(120) NOT NULL, "notes" text NOT NULL, "created_at" datetime NOT NULL, "created_by_id" bigint NULL REFERENCES "accounts_user" ("id") DEFERRABLE INITIALLY DEFERRED, "variant_id" bigint NOT NULL REFERENCES "catalog_productvariant" ("id") DEFERRABLE INITIALLY DEFERRED);
--
-- Create model Inventory
--
CREATE TABLE "inventory_inventory" ("id" integer NOT NULL PRIMARY KEY AUTOINCREMENT, "quantity_on_hand" integer unsigned NOT NULL CHECK ("quantity_on_hand" >= 0), "quantity_reserved" integer unsigned NOT NULL CHECK ("quantity_reserved" >= 0), "average_unit_cost" decimal NOT NULL, "reorder_level" integer unsigned NOT NULL CHECK ("reorder_level" >= 0), "updated_at" datetime NOT NULL, "variant_id" bigint NOT NULL UNIQUE REFERENCES "catalog_productvariant" ("id") DEFERRABLE INITIALLY DEFERRED, CONSTRAINT "chk_reserved_lte_on_hand" CHECK ("quantity_reserved" <= ("quantity_on_hand")));
--
-- Create model RestockNotification
--
CREATE TABLE "inventory_restocknotification" ("id" integer NOT NULL PRIMARY KEY AUTOINCREMENT, "email" varchar(254) NOT NULL, "is_notified" bool NOT NULL, "notified_at" datetime NULL, "created_at" datetime NOT NULL, "customer_id" bigint NULL REFERENCES "accounts_user" ("id") DEFERRABLE INITIALLY DEFERRED, "variant_id" bigint NOT NULL REFERENCES "catalog_productvariant" ("id") DEFERRABLE INITIALLY DEFERRED);
CREATE INDEX "inventory_stockmovement_created_by_id_9a39cb99" ON "inventory_stockmovement" ("created_by_id");
CREATE INDEX "inventory_stockmovement_variant_id_ddd5a752" ON "inventory_stockmovement" ("variant_id");
CREATE UNIQUE INDEX "uniq_pending_restock_alert" ON "inventory_restocknotification" ("variant_id", "email") WHERE NOT "is_notified";
CREATE INDEX "inventory_restocknotification_customer_id_fa176429" ON "inventory_restocknotification" ("customer_id");
CREATE INDEX "inventory_restocknotification_variant_id_06729fa7" ON "inventory_restocknotification" ("variant_id");
COMMIT;

-- === inventory 0002_rawmaterial_materialmovement ===
BEGIN;
--
-- Create model RawMaterial
--
CREATE TABLE "inventory_rawmaterial" ("id" integer NOT NULL PRIMARY KEY AUTOINCREMENT, "name" varchar(150) NOT NULL, "sku" varchar(60) NOT NULL UNIQUE, "unit" varchar(20) NOT NULL, "quantity_on_hand" decimal NOT NULL, "reorder_level" decimal NOT NULL, "unit_cost" decimal NOT NULL, "is_active" bool NOT NULL, "updated_at" datetime NOT NULL, "supplier_id" bigint NULL REFERENCES "purchasing_supplier" ("id") DEFERRABLE INITIALLY DEFERRED);
--
-- Create model MaterialMovement
--
CREATE TABLE "inventory_materialmovement" ("id" integer NOT NULL PRIMARY KEY AUTOINCREMENT, "movement_type" varchar(20) NOT NULL, "quantity" decimal NOT NULL, "unit_cost" decimal NOT NULL, "reference" varchar(120) NOT NULL, "notes" text NOT NULL, "created_at" datetime NOT NULL, "created_by_id" bigint NULL REFERENCES "accounts_user" ("id") DEFERRABLE INITIALLY DEFERRED, "material_id" bigint NOT NULL REFERENCES "inventory_rawmaterial" ("id") DEFERRABLE INITIALLY DEFERRED);
CREATE INDEX "inventory_rawmaterial_supplier_id_3e71525e" ON "inventory_rawmaterial" ("supplier_id");
CREATE INDEX "inventory_materialmovement_created_by_id_24045d7e" ON "inventory_materialmovement" ("created_by_id");
CREATE INDEX "inventory_materialmovement_material_id_0386cf64" ON "inventory_materialmovement" ("material_id");
COMMIT;

-- === purchasing 0001_initial ===
BEGIN;
--
-- Create model Supplier
--
CREATE TABLE "purchasing_supplier" ("id" integer NOT NULL PRIMARY KEY AUTOINCREMENT, "name" varchar(150) NOT NULL, "contact_person" varchar(120) NOT NULL, "phone" varchar(30) NOT NULL, "address" varchar(255) NOT NULL, "email" varchar(254) NOT NULL, "is_active" bool NOT NULL, "created_at" datetime NOT NULL);
--
-- Create model Purchase
--
CREATE TABLE "purchasing_purchase" ("id" integer NOT NULL PRIMARY KEY AUTOINCREMENT, "purchase_number" varchar(60) NOT NULL UNIQUE, "purchase_date" date NOT NULL, "total_amount" decimal NOT NULL, "status" varchar(20) NOT NULL, "notes" text NOT NULL, "received_at" datetime NULL, "created_at" datetime NOT NULL, "created_by_id" bigint NULL REFERENCES "accounts_user" ("id") DEFERRABLE INITIALLY DEFERRED, "supplier_id" bigint NOT NULL REFERENCES "purchasing_supplier" ("id") DEFERRABLE INITIALLY DEFERRED);
--
-- Create model PurchaseItem
--
CREATE TABLE "purchasing_purchaseitem" ("id" integer NOT NULL PRIMARY KEY AUTOINCREMENT, "quantity" integer unsigned NOT NULL CHECK ("quantity" >= 0), "unit_cost" decimal NOT NULL, "total_cost" decimal NOT NULL, "product_variant_id" bigint NOT NULL REFERENCES "catalog_productvariant" ("id") DEFERRABLE INITIALLY DEFERRED, "purchase_id" bigint NOT NULL REFERENCES "purchasing_purchase" ("id") DEFERRABLE INITIALLY DEFERRED, CONSTRAINT "chk_purchase_item_qty_gte_1" CHECK ("quantity" >= 1), CONSTRAINT "chk_purchase_item_unit_cost_non_neg" CHECK ("unit_cost" >= '0.00'));
CREATE INDEX "purchasing_purchase_created_by_id_301d08f2" ON "purchasing_purchase" ("created_by_id");
CREATE INDEX "purchasing_purchase_supplier_id_61e6418c" ON "purchasing_purchase" ("supplier_id");
CREATE INDEX "purchasing_purchaseitem_product_variant_id_3592adb7" ON "purchasing_purchaseitem" ("product_variant_id");
CREATE INDEX "purchasing_purchaseitem_purchase_id_5b232327" ON "purchasing_purchaseitem" ("purchase_id");
COMMIT;

-- === manufacturing 0001_initial ===
BEGIN;
--
-- Create model ManufacturingCost
--
CREATE TABLE "manufacturing_manufacturingcost" ("id" integer NOT NULL PRIMARY KEY AUTOINCREMENT, "batch_number" varchar(60) NOT NULL UNIQUE, "material_cost" decimal NOT NULL, "labor_cost" decimal NOT NULL, "other_production_cost" decimal NOT NULL, "total_production_cost" decimal NOT NULL, "quantity_produced" integer unsigned NOT NULL CHECK ("quantity_produced" >= 0), "unit_production_cost" decimal NOT NULL, "production_date" date NOT NULL, "notes" text NOT NULL, "created_at" datetime NOT NULL, "product_variant_id" bigint NOT NULL REFERENCES "catalog_productvariant" ("id") DEFERRABLE INITIALLY DEFERRED, "recorded_by_id" bigint NULL REFERENCES "accounts_user" ("id") DEFERRABLE INITIALLY DEFERRED, CONSTRAINT "chk_mfg_qty_produced_gte_1" CHECK ("quantity_produced" >= 1));
CREATE INDEX "manufacturing_manufacturingcost_product_variant_id_c2e80faf" ON "manufacturing_manufacturingcost" ("product_variant_id");
CREATE INDEX "manufacturing_manufacturingcost_recorded_by_id_05ef952f" ON "manufacturing_manufacturingcost" ("recorded_by_id");
COMMIT;

-- === cart 0001_initial ===
BEGIN;
--
-- Create model Cart
--
CREATE TABLE "cart_cart" ("id" integer NOT NULL PRIMARY KEY AUTOINCREMENT, "created_at" datetime NOT NULL, "updated_at" datetime NOT NULL, "customer_id" bigint NOT NULL UNIQUE REFERENCES "accounts_user" ("id") DEFERRABLE INITIALLY DEFERRED);
--
-- Create model CartItem
--
CREATE TABLE "cart_cartitem" ("id" integer NOT NULL PRIMARY KEY AUTOINCREMENT, "quantity" integer unsigned NOT NULL CHECK ("quantity" >= 0), "added_at" datetime NOT NULL, "cart_id" bigint NOT NULL REFERENCES "cart_cart" ("id") DEFERRABLE INITIALLY DEFERRED, "product_variant_id" bigint NOT NULL REFERENCES "catalog_productvariant" ("id") DEFERRABLE INITIALLY DEFERRED, CONSTRAINT "uniq_variant_per_cart" UNIQUE ("cart_id", "product_variant_id"), CONSTRAINT "chk_cart_item_qty_gte_1" CHECK ("quantity" >= 1));
CREATE INDEX "cart_cartitem_cart_id_370ad265" ON "cart_cartitem" ("cart_id");
CREATE INDEX "cart_cartitem_product_variant_id_adf3444f" ON "cart_cartitem" ("product_variant_id");
COMMIT;

-- === orders 0001_initial ===
BEGIN;
--
-- Create model Order
--
CREATE TABLE "orders_order" ("id" integer NOT NULL PRIMARY KEY AUTOINCREMENT, "order_number" varchar(60) NOT NULL UNIQUE, "subtotal" decimal NOT NULL, "discount" decimal NOT NULL, "delivery_fee" decimal NOT NULL, "total_amount" decimal NOT NULL, "payment_status" varchar(20) NOT NULL, "order_status" varchar(25) NOT NULL, "delivery_address_snapshot" text NOT NULL CHECK ((JSON_VALID("delivery_address_snapshot") OR "delivery_address_snapshot" IS NULL)), "notes" text NOT NULL, "created_at" datetime NOT NULL, "updated_at" datetime NOT NULL, "customer_id" bigint NOT NULL REFERENCES "accounts_user" ("id") DEFERRABLE INITIALLY DEFERRED);
--
-- Create model OrderItem
--
CREATE TABLE "orders_orderitem" ("id" integer NOT NULL PRIMARY KEY AUTOINCREMENT, "product_name_snapshot" varchar(200) NOT NULL, "variant_snapshot" varchar(200) NOT NULL, "quantity" integer unsigned NOT NULL CHECK ("quantity" >= 0), "unit_selling_price" decimal NOT NULL, "unit_cost_snapshot" decimal NOT NULL, "subtotal" decimal NOT NULL, "order_id" bigint NOT NULL REFERENCES "orders_order" ("id") DEFERRABLE INITIALLY DEFERRED, "product_variant_id" bigint NOT NULL REFERENCES "catalog_productvariant" ("id") DEFERRABLE INITIALLY DEFERRED);
--
-- Create model ReturnRequest
--
CREATE TABLE "orders_returnrequest" ("id" integer NOT NULL PRIMARY KEY AUTOINCREMENT, "quantity" integer unsigned NOT NULL CHECK ("quantity" >= 0), "reason" text NOT NULL, "status" varchar(20) NOT NULL, "refund_amount" decimal NOT NULL, "admin_notes" text NOT NULL, "created_at" datetime NOT NULL, "updated_at" datetime NOT NULL, "customer_id" bigint NOT NULL REFERENCES "accounts_user" ("id") DEFERRABLE INITIALLY DEFERRED, "order_item_id" bigint NOT NULL REFERENCES "orders_orderitem" ("id") DEFERRABLE INITIALLY DEFERRED);
--
-- Create constraint chk_order_item_qty_gte_1 on model orderitem
--
CREATE TABLE "new__orders_orderitem" ("id" integer NOT NULL PRIMARY KEY AUTOINCREMENT, "product_name_snapshot" varchar(200) NOT NULL, "variant_snapshot" varchar(200) NOT NULL, "quantity" integer unsigned NOT NULL CHECK ("quantity" >= 0), "unit_selling_price" decimal NOT NULL, "unit_cost_snapshot" decimal NOT NULL, "subtotal" decimal NOT NULL, "order_id" bigint NOT NULL REFERENCES "orders_order" ("id") DEFERRABLE INITIALLY DEFERRED, "product_variant_id" bigint NOT NULL REFERENCES "catalog_productvariant" ("id") DEFERRABLE INITIALLY DEFERRED, CONSTRAINT "chk_order_item_qty_gte_1" CHECK ("quantity" >= 1));
INSERT INTO "new__orders_orderitem" ("id", "product_name_snapshot", "variant_snapshot", "quantity", "unit_selling_price", "unit_cost_snapshot", "subtotal", "order_id", "product_variant_id") SELECT "id", "product_name_snapshot", "variant_snapshot", "quantity", "unit_selling_price", "unit_cost_snapshot", "subtotal", "order_id", "product_variant_id" FROM "orders_orderitem";
DROP TABLE "orders_orderitem";
ALTER TABLE "new__orders_orderitem" RENAME TO "orders_orderitem";
CREATE INDEX "orders_order_customer_id_0b76f6a4" ON "orders_order" ("customer_id");
CREATE INDEX "orders_returnrequest_customer_id_f9ededca" ON "orders_returnrequest" ("customer_id");
CREATE INDEX "orders_returnrequest_order_item_id_b3d5cc1f" ON "orders_returnrequest" ("order_item_id");
CREATE INDEX "orders_orderitem_order_id_fe61a34d" ON "orders_orderitem" ("order_id");
CREATE INDEX "orders_orderitem_product_variant_id_148aec19" ON "orders_orderitem" ("product_variant_id");
COMMIT;

-- === custom_furniture 0001_initial ===
BEGIN;
--
-- Create model CustomDesign
--
CREATE TABLE "custom_furniture_customdesign" ("id" integer NOT NULL PRIMARY KEY AUTOINCREMENT, "name" varchar(200) NOT NULL, "description" text NOT NULL, "cover_image" varchar(100) NULL, "reference_url" varchar(200) NOT NULL, "is_active" bool NOT NULL, "created_at" datetime NOT NULL, "category_id" bigint NOT NULL REFERENCES "catalog_category" ("id") DEFERRABLE INITIALLY DEFERRED);
--
-- Create model CustomDesignImage
--
CREATE TABLE "custom_furniture_customdesignimage" ("id" integer NOT NULL PRIMARY KEY AUTOINCREMENT, "image" varchar(100) NOT NULL, "display_order" integer unsigned NOT NULL CHECK ("display_order" >= 0), "design_id" bigint NOT NULL REFERENCES "custom_furniture_customdesign" ("id") DEFERRABLE INITIALLY DEFERRED);
--
-- Create model CustomFurnitureRequest
--
CREATE TABLE "custom_furniture_customfurniturerequest" ("id" integer NOT NULL PRIMARY KEY AUTOINCREMENT, "request_number" varchar(60) NOT NULL UNIQUE, "description" text NOT NULL, "preferred_material" varchar(120) NOT NULL, "preferred_color" varchar(80) NOT NULL, "width" decimal NULL, "height" decimal NULL, "depth" decimal NULL, "quantity" integer unsigned NOT NULL CHECK ("quantity" >= 0), "customer_reference_url" varchar(200) NOT NULL, "contact_phone" varchar(30) NOT NULL, "preferred_contact_method" varchar(20) NOT NULL, "status" varchar(20) NOT NULL, "admin_notes" text NOT NULL, "created_at" datetime NOT NULL, "updated_at" datetime NOT NULL, "customer_id" bigint NOT NULL REFERENCES "accounts_user" ("id") DEFERRABLE INITIALLY DEFERRED, "furniture_type_id" bigint NULL REFERENCES "catalog_category" ("id") DEFERRABLE INITIALLY DEFERRED, "selected_design_id" bigint NULL REFERENCES "custom_furniture_customdesign" ("id") DEFERRABLE INITIALLY DEFERRED);
--
-- Create model CustomRequestImage
--
CREATE TABLE "custom_furniture_customrequestimage" ("id" integer NOT NULL PRIMARY KEY AUTOINCREMENT, "image" varchar(100) NOT NULL, "uploaded_at" datetime NOT NULL, "request_id" bigint NOT NULL REFERENCES "custom_furniture_customfurniturerequest" ("id") DEFERRABLE INITIALLY DEFERRED);
--
-- Create model Quotation
--
CREATE TABLE "custom_furniture_quotation" ("id" integer NOT NULL PRIMARY KEY AUTOINCREMENT, "quotation_number" varchar(60) NOT NULL UNIQUE, "material_cost" decimal NOT NULL, "labor_cost" decimal NOT NULL, "other_cost" decimal NOT NULL, "delivery_cost" decimal NOT NULL, "total_amount" decimal NOT NULL, "deposit_amount" decimal NOT NULL, "balance_amount" decimal NOT NULL, "valid_until" date NOT NULL, "status" varchar(20) NOT NULL, "admin_notes" text NOT NULL, "created_at" datetime NOT NULL, "updated_at" datetime NOT NULL, "request_id" bigint NOT NULL REFERENCES "custom_furniture_customfurniturerequest" ("id") DEFERRABLE INITIALLY DEFERRED);
--
-- Create model CustomOrder
--
CREATE TABLE "custom_furniture_customorder" ("id" integer NOT NULL PRIMARY KEY AUTOINCREMENT, "order_number" varchar(60) NOT NULL UNIQUE, "total_amount" decimal NOT NULL, "deposit_required" decimal NOT NULL, "deposit_paid" decimal NOT NULL, "balance_due" decimal NOT NULL, "production_status" varchar(25) NOT NULL, "delivery_status" varchar(20) NOT NULL, "delivery_address_snapshot" text NOT NULL CHECK ((JSON_VALID("delivery_address_snapshot") OR "delivery_address_snapshot" IS NULL)), "created_at" datetime NOT NULL, "updated_at" datetime NOT NULL, "customer_id" bigint NOT NULL REFERENCES "accounts_user" ("id") DEFERRABLE INITIALLY DEFERRED, "request_id" bigint NOT NULL UNIQUE REFERENCES "custom_furniture_customfurniturerequest" ("id") DEFERRABLE INITIALLY DEFERRED, "accepted_quotation_id" bigint NOT NULL UNIQUE REFERENCES "custom_furniture_quotation" ("id") DEFERRABLE INITIALLY DEFERRED);
--
-- Create constraint chk_quotation_amounts_non_neg on model quotation
--
CREATE TABLE "new__custom_furniture_quotation" ("id" integer NOT NULL PRIMARY KEY AUTOINCREMENT, "quotation_number" varchar(60) NOT NULL UNIQUE, "material_cost" decimal NOT NULL, "labor_cost" decimal NOT NULL, "other_cost" decimal NOT NULL, "delivery_cost" decimal NOT NULL, "total_amount" decimal NOT NULL, "deposit_amount" decimal NOT NULL, "balance_amount" decimal NOT NULL, "valid_until" date NOT NULL, "status" varchar(20) NOT NULL, "admin_notes" text NOT NULL, "created_at" datetime NOT NULL, "updated_at" datetime NOT NULL, "request_id" bigint NOT NULL REFERENCES "custom_furniture_customfurniturerequest" ("id") DEFERRABLE INITIALLY DEFERRED, CONSTRAINT "chk_quotation_amounts_non_neg" CHECK (("total_amount" >= '0.00' AND "deposit_amount" >= '0.00' AND "balance_amount" >= '0.00')));
INSERT INTO "new__custom_furniture_quotation" ("id", "quotation_number", "material_cost", "labor_cost", "other_cost", "delivery_cost", "total_amount", "deposit_amount", "balance_amount", "valid_until", "status", "admin_notes", "created_at", "updated_at", "request_id") SELECT "id", "quotation_number", "material_cost", "labor_cost", "other_cost", "delivery_cost", "total_amount", "deposit_amount", "balance_amount", "valid_until", "status", "admin_notes", "created_at", "updated_at", "request_id" FROM "custom_furniture_quotation";
DROP TABLE "custom_furniture_quotation";
ALTER TABLE "new__custom_furniture_quotation" RENAME TO "custom_furniture_quotation";
CREATE INDEX "custom_furniture_customdesign_category_id_aabc6232" ON "custom_furniture_customdesign" ("category_id");
CREATE INDEX "custom_furniture_customdesignimage_design_id_9f10783c" ON "custom_furniture_customdesignimage" ("design_id");
CREATE INDEX "custom_furniture_customfurniturerequest_customer_id_834095b1" ON "custom_furniture_customfurniturerequest" ("customer_id");
CREATE INDEX "custom_furniture_customfurniturerequest_furniture_type_id_8c5ccd89" ON "custom_furniture_customfurniturerequest" ("furniture_type_id");
CREATE INDEX "custom_furniture_customfurniturerequest_selected_design_id_3316b75c" ON "custom_furniture_customfurniturerequest" ("selected_design_id");
CREATE INDEX "custom_furniture_customrequestimage_request_id_81767c84" ON "custom_furniture_customrequestimage" ("request_id");
CREATE INDEX "custom_furniture_customorder_customer_id_9a7cf494" ON "custom_furniture_customorder" ("customer_id");
CREATE INDEX "custom_furniture_quotation_request_id_b59dc1df" ON "custom_furniture_quotation" ("request_id");
COMMIT;

-- === custom_furniture 0002_designart_designartbooking ===
BEGIN;
--
-- Create model DesignArt
--
CREATE TABLE "custom_furniture_designart" ("id" integer NOT NULL PRIMARY KEY AUTOINCREMENT, "title" varchar(200) NOT NULL, "origin_country" varchar(100) NOT NULL, "description" text NOT NULL, "image" varchar(100) NULL, "estimated_price" decimal NULL, "lead_time_days" integer unsigned NOT NULL CHECK ("lead_time_days" >= 0), "is_active" bool NOT NULL, "created_at" datetime NOT NULL, "category_id" bigint NULL REFERENCES "catalog_category" ("id") DEFERRABLE INITIALLY DEFERRED);
--
-- Create model DesignArtBooking
--
CREATE TABLE "custom_furniture_designartbooking" ("id" integer NOT NULL PRIMARY KEY AUTOINCREMENT, "booking_number" varchar(60) NOT NULL UNIQUE, "contact_phone" varchar(30) NOT NULL, "preferred_color" varchar(80) NOT NULL, "preferred_material" varchar(120) NOT NULL, "dimensions_notes" varchar(200) NOT NULL, "quantity" integer unsigned NOT NULL CHECK ("quantity" >= 0), "notes" text NOT NULL, "agreed_price" decimal NULL, "status" varchar(20) NOT NULL, "admin_notes" text NOT NULL, "created_at" datetime NOT NULL, "updated_at" datetime NOT NULL, "customer_id" bigint NOT NULL REFERENCES "accounts_user" ("id") DEFERRABLE INITIALLY DEFERRED, "design_art_id" bigint NOT NULL REFERENCES "custom_furniture_designart" ("id") DEFERRABLE INITIALLY DEFERRED);
CREATE INDEX "custom_furniture_designart_category_id_58feb7d9" ON "custom_furniture_designart" ("category_id");
CREATE INDEX "custom_furniture_designartbooking_customer_id_c367cf25" ON "custom_furniture_designartbooking" ("customer_id");
CREATE INDEX "custom_furniture_designartbooking_design_art_id_d6a5c8d3" ON "custom_furniture_designartbooking" ("design_art_id");
COMMIT;

-- === payments 0001_initial ===
BEGIN;
--
-- Create model PaymentWebhookEvent
--
CREATE TABLE "payments_paymentwebhookevent" ("id" integer NOT NULL PRIMARY KEY AUTOINCREMENT, "event_reference" varchar(160) NOT NULL UNIQUE, "payload" text NOT NULL CHECK ((JSON_VALID("payload") OR "payload" IS NULL)), "processed" bool NOT NULL, "received_at" datetime NOT NULL);
--
-- Create model Payment
--
CREATE TABLE "payments_payment" ("id" integer NOT NULL PRIMARY KEY AUTOINCREMENT, "amount" decimal NOT NULL, "currency" varchar(10) NOT NULL, "payment_provider" varchar(20) NOT NULL, "transaction_reference" varchar(120) NOT NULL UNIQUE, "payment_type" varchar(20) NOT NULL, "status" varchar(20) NOT NULL, "checkout_url" varchar(200) NOT NULL, "paid_at" datetime NULL, "created_at" datetime NOT NULL, "custom_order_id" bigint NULL REFERENCES "custom_furniture_customorder" ("id") DEFERRABLE INITIALLY DEFERRED, "customer_id" bigint NOT NULL REFERENCES "accounts_user" ("id") DEFERRABLE INITIALLY DEFERRED, "ready_made_order_id" bigint NULL REFERENCES "orders_order" ("id") DEFERRABLE INITIALLY DEFERRED);
--
-- Create model PaymentAttempt
--
CREATE TABLE "payments_paymentattempt" ("id" integer NOT NULL PRIMARY KEY AUTOINCREMENT, "attempt_reference" varchar(120) NOT NULL UNIQUE, "status" varchar(30) NOT NULL, "gateway_response" text NOT NULL CHECK ((JSON_VALID("gateway_response") OR "gateway_response" IS NULL)), "created_at" datetime NOT NULL, "payment_id" bigint NOT NULL REFERENCES "payments_payment" ("id") DEFERRABLE INITIALLY DEFERRED);
--
-- Create constraint chk_payment_exactly_one_order_type on model payment
--
CREATE TABLE "new__payments_payment" ("id" integer NOT NULL PRIMARY KEY AUTOINCREMENT, "amount" decimal NOT NULL, "currency" varchar(10) NOT NULL, "payment_provider" varchar(20) NOT NULL, "transaction_reference" varchar(120) NOT NULL UNIQUE, "payment_type" varchar(20) NOT NULL, "status" varchar(20) NOT NULL, "checkout_url" varchar(200) NOT NULL, "paid_at" datetime NULL, "created_at" datetime NOT NULL, "custom_order_id" bigint NULL REFERENCES "custom_furniture_customorder" ("id") DEFERRABLE INITIALLY DEFERRED, "customer_id" bigint NOT NULL REFERENCES "accounts_user" ("id") DEFERRABLE INITIALLY DEFERRED, "ready_made_order_id" bigint NULL REFERENCES "orders_order" ("id") DEFERRABLE INITIALLY DEFERRED, CONSTRAINT "chk_payment_exactly_one_order_type" CHECK ((("custom_order_id" IS NULL AND "ready_made_order_id" IS NOT NULL) OR ("custom_order_id" IS NOT NULL AND "ready_made_order_id" IS NULL))));
INSERT INTO "new__payments_payment" ("id", "amount", "currency", "payment_provider", "transaction_reference", "payment_type", "status", "checkout_url", "paid_at", "created_at", "custom_order_id", "customer_id", "ready_made_order_id") SELECT "id", "amount", "currency", "payment_provider", "transaction_reference", "payment_type", "status", "checkout_url", "paid_at", "created_at", "custom_order_id", "customer_id", "ready_made_order_id" FROM "payments_payment";
DROP TABLE "payments_payment";
ALTER TABLE "new__payments_payment" RENAME TO "payments_payment";
CREATE INDEX "payments_paymentattempt_payment_id_00f3a0be" ON "payments_paymentattempt" ("payment_id");
CREATE INDEX "payments_payment_custom_order_id_4acf5ba3" ON "payments_payment" ("custom_order_id");
CREATE INDEX "payments_payment_customer_id_8b4d6141" ON "payments_payment" ("customer_id");
CREATE INDEX "payments_payment_ready_made_order_id_5a3b0f56" ON "payments_payment" ("ready_made_order_id");
--
-- Create constraint chk_payment_amount_positive on model payment
--
CREATE TABLE "new__payments_payment" ("id" integer NOT NULL PRIMARY KEY AUTOINCREMENT, "amount" decimal NOT NULL, "currency" varchar(10) NOT NULL, "payment_provider" varchar(20) NOT NULL, "transaction_reference" varchar(120) NOT NULL UNIQUE, "payment_type" varchar(20) NOT NULL, "status" varchar(20) NOT NULL, "checkout_url" varchar(200) NOT NULL, "paid_at" datetime NULL, "created_at" datetime NOT NULL, "custom_order_id" bigint NULL REFERENCES "custom_furniture_customorder" ("id") DEFERRABLE INITIALLY DEFERRED, "customer_id" bigint NOT NULL REFERENCES "accounts_user" ("id") DEFERRABLE INITIALLY DEFERRED, "ready_made_order_id" bigint NULL REFERENCES "orders_order" ("id") DEFERRABLE INITIALLY DEFERRED, CONSTRAINT "chk_payment_exactly_one_order_type" CHECK ((("custom_order_id" IS NULL AND "ready_made_order_id" IS NOT NULL) OR ("custom_order_id" IS NOT NULL AND "ready_made_order_id" IS NULL))), CONSTRAINT "chk_payment_amount_positive" CHECK ("amount" > '0.00'));
INSERT INTO "new__payments_payment" ("id", "amount", "currency", "payment_provider", "transaction_reference", "payment_type", "status", "checkout_url", "paid_at", "created_at", "custom_order_id", "customer_id", "ready_made_order_id") SELECT "id", "amount", "currency", "payment_provider", "transaction_reference", "payment_type", "status", "checkout_url", "paid_at", "created_at", "custom_order_id", "customer_id", "ready_made_order_id" FROM "payments_payment";
DROP TABLE "payments_payment";
ALTER TABLE "new__payments_payment" RENAME TO "payments_payment";
CREATE INDEX "payments_payment_custom_order_id_4acf5ba3" ON "payments_payment" ("custom_order_id");
CREATE INDEX "payments_payment_customer_id_8b4d6141" ON "payments_payment" ("customer_id");
CREATE INDEX "payments_payment_ready_made_order_id_5a3b0f56" ON "payments_payment" ("ready_made_order_id");
COMMIT;

-- === deliveries 0001_initial ===
BEGIN;
--
-- Create model Delivery
--
CREATE TABLE "deliveries_delivery" ("id" integer NOT NULL PRIMARY KEY AUTOINCREMENT, "delivery_status" varchar(20) NOT NULL, "tracking_reference" varchar(80) NOT NULL UNIQUE, "driver_name" varchar(120) NOT NULL, "driver_phone" varchar(30) NOT NULL, "scheduled_date" date NULL, "delivered_at" datetime NULL, "installation_notes" text NOT NULL, "created_at" datetime NOT NULL, "updated_at" datetime NOT NULL, "custom_order_id" bigint NULL UNIQUE REFERENCES "custom_furniture_customorder" ("id") DEFERRABLE INITIALLY DEFERRED, "ready_made_order_id" bigint NULL UNIQUE REFERENCES "orders_order" ("id") DEFERRABLE INITIALLY DEFERRED, CONSTRAINT "chk_delivery_exactly_one_order_type" CHECK ((("custom_order_id" IS NULL AND "ready_made_order_id" IS NOT NULL) OR ("custom_order_id" IS NOT NULL AND "ready_made_order_id" IS NULL))));
COMMIT;

-- === finance 0001_initial ===
BEGIN;
--
-- Create model ExpenseCategory
--
CREATE TABLE "finance_expensecategory" ("id" integer NOT NULL PRIMARY KEY AUTOINCREMENT, "name" varchar(120) NOT NULL UNIQUE, "description" text NOT NULL, "is_active" bool NOT NULL);
--
-- Create model AuditLog
--
CREATE TABLE "finance_auditlog" ("id" integer NOT NULL PRIMARY KEY AUTOINCREMENT, "action" varchar(100) NOT NULL, "model_name" varchar(100) NOT NULL, "object_id" varchar(64) NOT NULL, "changes" text NOT NULL CHECK ((JSON_VALID("changes") OR "changes" IS NULL)), "created_at" datetime NOT NULL, "actor_id" bigint NULL REFERENCES "accounts_user" ("id") DEFERRABLE INITIALLY DEFERRED);
--
-- Create model OperatingExpense
--
CREATE TABLE "finance_operatingexpense" ("id" integer NOT NULL PRIMARY KEY AUTOINCREMENT, "description" varchar(255) NOT NULL, "amount" decimal NOT NULL, "expense_date" date NOT NULL, "frequency" varchar(20) NOT NULL, "start_date" date NOT NULL, "end_date" date NULL, "is_active" bool NOT NULL, "created_at" datetime NOT NULL, "category_id" bigint NOT NULL REFERENCES "finance_expensecategory" ("id") DEFERRABLE INITIALLY DEFERRED, "created_by_id" bigint NULL REFERENCES "accounts_user" ("id") DEFERRABLE INITIALLY DEFERRED, CONSTRAINT "chk_expense_amount_positive" CHECK ("amount" > '0.00'));
CREATE INDEX "finance_auditlog_actor_id_573ae9fc" ON "finance_auditlog" ("actor_id");
CREATE INDEX "finance_operatingexpense_category_id_a23ce78c" ON "finance_operatingexpense" ("category_id");
CREATE INDEX "finance_operatingexpense_created_by_id_ef98ce33" ON "finance_operatingexpense" ("created_by_id");
COMMIT;

-- === reviews 0001_initial ===
BEGIN;
--
-- Create model Review
--
CREATE TABLE "reviews_review" ("id" integer NOT NULL PRIMARY KEY AUTOINCREMENT, "rating" smallint unsigned NOT NULL CHECK ("rating" >= 0), "comment" text NOT NULL, "is_verified_purchase" bool NOT NULL, "created_at" datetime NOT NULL, "updated_at" datetime NOT NULL, "customer_id" bigint NOT NULL REFERENCES "accounts_user" ("id") DEFERRABLE INITIALLY DEFERRED, "product_id" bigint NOT NULL REFERENCES "catalog_product" ("id") DEFERRABLE INITIALLY DEFERRED, CONSTRAINT "uniq_review_per_customer_product" UNIQUE ("customer_id", "product_id"), CONSTRAINT "chk_review_rating_1_to_5" CHECK (("rating" >= 1 AND "rating" <= 5)));
CREATE INDEX "reviews_review_customer_id_17e79eab" ON "reviews_review" ("customer_id");
CREATE INDEX "reviews_review_product_id_ce2fa4c6" ON "reviews_review" ("product_id");
COMMIT;

