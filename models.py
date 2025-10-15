from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()

# Products Table with vendor_serial_number field
class Product(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    hpart = db.Column(db.String(50), unique=True, nullable=False)
    name = db.Column(db.String(100), nullable=False)
    standard_cost = db.Column(db.Float, nullable=False)
    vendor_serial_number = db.Column(db.String(50))  # New field for vendor serial number

# Suppliers Table with additional fields (telephone, address)
class Supplier(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    contact_details = db.Column(db.String(200))
    telephone = db.Column(db.String(20))  # New field for telephone number
    address = db.Column(db.String(200))   # New field for address

# Purchase Orders Table
class PurchaseOrder(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    supplier_id = db.Column(db.Integer, db.ForeignKey('supplier.id'), nullable=False)
    po_date = db.Column(db.Date)
    delivery_date = db.Column(db.Date)
    status = db.Column(db.String(50))  # e.g., Ordered, Partially Received, etc.
    supplier = db.relationship('Supplier', backref=db.backref('purchase_orders', lazy=True))

# PO Line Items Table
class POLine(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    po_id = db.Column(db.Integer, db.ForeignKey('purchase_order.id'), nullable=False)
    product_id = db.Column(db.Integer, db.ForeignKey('product.id'), nullable=False)
    quoted_price = db.Column(db.Float)
    invoiced_price = db.Column(db.Float)
    quantity = db.Column(db.Integer, nullable=False)
    purchase_order = db.relationship('PurchaseOrder', backref=db.backref('line_items', lazy=True))
    product = db.relationship('Product', backref=db.backref('po_lines', lazy=True))

# Vendor Templates Table (Header)
class VendorTemplate(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    template_name = db.Column(db.String(100), nullable=False)
    supplier_id = db.Column(db.Integer, db.ForeignKey('supplier.id'))
    created_date = db.Column(db.Date)
    supplier = db.relationship('Supplier', backref=db.backref('vendor_templates', lazy=True))

# Vendor Template Line Items Table
class TemplateLine(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    template_id = db.Column(db.Integer, db.ForeignKey('vendor_template.id'), nullable=False)
    product_id = db.Column(db.Integer, db.ForeignKey('product.id'), nullable=False)
    default_quoted_price = db.Column(db.Float)
    default_quantity = db.Column(db.Integer, nullable=False)
    vendor_template = db.relationship('VendorTemplate', backref=db.backref('template_lines', lazy=True))
    product = db.relationship('Product', backref=db.backref('template_lines', lazy=True))

# Attachments Table
class Attachment(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    reference_id = db.Column(db.Integer, nullable=False)
    reference_type = db.Column(db.String(50), nullable=False)  # e.g., 'PO', 'Template'
    file_name = db.Column(db.String(100), nullable=False)
    file_path = db.Column(db.String(200), nullable=False)
    file_type = db.Column(db.String(50))
    upload_date = db.Column(db.DateTime)
    description = db.Column(db.String(200))
