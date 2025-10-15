from flask import Flask, render_template, request, redirect, url_for, flash
from flask_sqlalchemy import SQLAlchemy
from flask_mail import Mail, Message
from datetime import date, datetime
import os
import pandas as pd
import pdfkit

# Import forms and models from your project files
from forms import PurchaseOrderForm, POLineForm, VendorForm, ProductForm
from models import db, Product, Supplier, PurchaseOrder, POLine, VendorTemplate, TemplateLine, Attachment

app = Flask(__name__)
# Make Python's built-in enumerate available in templates
app.jinja_env.globals.update(enumerate=enumerate)

# Basic configuration
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///po_tool.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['SECRET_KEY'] = 'your_secret_key'  # Replace with your secure key
app.config['UPLOAD_FOLDER'] = os.path.join(os.getcwd(), 'uploads')

# Email configuration (update these values to your settings)
app.config['MAIL_SERVER'] = 'smtp.office365.com'
app.config['MAIL_PORT'] = 587
app.config['MAIL_USE_TLS'] = True
app.config['MAIL_USERNAME'] = 'tcasavan@woodproductsinc.net'
app.config['MAIL_PASSWORD'] = '$Aec9322!'
app.config['MAIL_DEFAULT_SENDER'] = 'tcasavan@woodproductsinc.net'

mail = Mail(app)

# Initialize the database
db.init_app(app)
with app.app_context():
    db.create_all()

print("DEBUG: Flask app started and database initialized.")

# Home page
@app.route('/')
def index():
    return render_template('index.html')

# Create Purchase Order (or Save as Template)
@app.route('/create_po', methods=['GET', 'POST'])
def create_po():
    print("DEBUG: create_po route accessed!")
    form = PurchaseOrderForm()
    if not form.po_date.data:
        form.po_date.data = date.today()
    # Populate supplier choices sorted alphabetically
    suppliers = Supplier.query.order_by(Supplier.name).all()
    form.supplier.choices = [(str(s.id), s.name) for s in suppliers]
    # Populate product choices sorted alphabetically
    products = Product.query.order_by(Product.name).all()
    product_choices = [(str(p.id), p.name) for p in products]
    for line_item in form.line_items:
        line_item.product.choices = product_choices

    if request.method == 'POST':
        if form.validate_on_submit():
            submit_action = request.form.get("submit_action")
            if submit_action == "template":
                template = VendorTemplate(
                    template_name=f"Template - {date.today()}",
                    supplier_id=int(form.supplier.data),
                    created_date=date.today()
                )
                db.session.add(template)
                db.session.commit()  # Generate template.id
                for line in form.line_items.data:
                    template_line = TemplateLine(
                        template_id=template.id,
                        product_id=int(line['product']),
                        default_quoted_price=line['quoted_price'],
                        default_quantity=line['quantity']
                    )
                    db.session.add(template_line)
                db.session.commit()
                flash("Template saved successfully!", "success")
                return redirect(url_for('index'))
            else:
                new_po = PurchaseOrder(
                    supplier_id=int(form.supplier.data),
                    po_date=form.po_date.data,
                    delivery_date=form.delivery_date.data,
                    status='Ordered'
                )
                db.session.add(new_po)
                db.session.commit()  # Generate new_po.id
                for line in form.line_items.data:
                    po_line = POLine(
                        po_id=new_po.id,
                        product_id=int(line['product']),
                        quoted_price=line['quoted_price'],
                        quantity=line['quantity']
                    )
                    db.session.add(po_line)
                db.session.commit()
                flash("Purchase Order created successfully!", "success")
                return redirect(url_for('print_po', po_id=new_po.id))
        else:
            flash("Form validation failed: " + str(form.errors), "danger")
    return render_template('create_po.html', form=form, products=products)

# Print Purchase Order (Print Preview)
@app.route('/print_po/<int:po_id>')
def print_po(po_id):
    po = PurchaseOrder.query.get_or_404(po_id)
    
    # Calculate each line's total and the grand total in Python
    line_totals = []
    for line in po.line_items:
        qp = line.quoted_price if line.quoted_price is not None else 0
        qty = line.quantity if line.quantity is not None else 0
        line_total = float(qp) * float(qty)
        line_totals.append((line, line_total))
    grand_total = sum(total for _, total in line_totals)
    
    return render_template('print_po.html', po=po, line_totals=line_totals, grand_total=grand_total)

# Email PDF option for Purchase Order
@app.route('/email_po/<int:po_id>', methods=['GET', 'POST'])
def email_po(po_id):
    po = PurchaseOrder.query.get_or_404(po_id)
    
    # Calculate line totals and grand total (replicating logic from /print_po)
    line_totals = []
    for line in po.line_items:
        qp = line.quoted_price if line.quoted_price is not None else 0
        qty = line.quantity if line.quantity is not None else 0
        total = float(qp) * float(qty)
        line_totals.append((line, total))
    grand_total = sum(total for _, total in line_totals)
    
    if request.method == 'POST':
        recipient = request.form.get('email')
        if not recipient:
            flash("Please provide an email address.", "danger")
            return redirect(request.url)
        
        # Render the print_po template, now with totals passed in
        rendered = render_template('print_po.html', po=po, line_totals=line_totals, grand_total=grand_total)
        
        # Configure pdfkit to use your wkhtmltopdf executable
        config = pdfkit.configuration(wkhtmltopdf='C:/Program Files/wkhtmltopdf/bin/wkhtmltopdf.exe')
        try:
            pdf = pdfkit.from_string(rendered, False, configuration=config)
        except Exception as e:
            flash(f"Error generating PDF: {str(e)}", "danger")
            return redirect(request.url)
        
        msg = Message("Your Purchase Order PDF", recipients=[recipient])
        msg.body = "Please find attached the PDF for your Purchase Order."
        msg.attach(f"PO_{po.id}.pdf", "application/pdf", pdf)
        try:
            mail.send(msg)
            flash("Email sent successfully!", "success")
        except Exception as e:
            flash(f"Failed to send email: {str(e)}", "danger")
        return redirect(url_for('print_po', po_id=po.id))
    
    # For GET requests, render the email form template.
    return render_template('email_po.html', po=po)

# List saved vendor templates
@app.route('/templates')
def templates_list():
    templates = VendorTemplate.query.order_by(VendorTemplate.created_date.desc()).all()
    return render_template('templates_list.html', templates=templates)

# Load a vendor template into a new PO form
@app.route('/load_template/<int:template_id>', methods=['GET'])
def load_template(template_id):
    # Retrieve the template from the database
    template = VendorTemplate.query.get_or_404(template_id)
    
    # Create a new Purchase Order form
    form = PurchaseOrderForm()
    
    # Populate supplier choices from all suppliers, then set the supplier from the template
    suppliers = Supplier.query.order_by(Supplier.name).all()
    form.supplier.choices = [(str(s.id), s.name) for s in suppliers]
    form.supplier.data = str(template.supplier.id)
    
    # Set default dates to today
    form.po_date.data = date.today()
    form.delivery_date.data = date.today()
    
    # Clear any existing line items
    while len(form.line_items) > 0:
        form.line_items.pop_entry()
    
    # Query all products (needed for product dropdowns)
    products = Product.query.order_by(Product.name).all()
    product_choices = [(str(p.id), p.name) for p in products]
    
    # Loop over the template's line items and append them to the form
    if template.template_lines:
        for t_line in template.template_lines:
            # Append a new line item to the form
            entry_index = len(form.line_items.entries)
            form.line_items.append_entry()
            
            # Access the newly appended line item subform
            line_form = form.line_items[entry_index]
            
            # Set the dropdown choices
            line_form.product.choices = product_choices
            
            # Assign the template values
            line_form.product.data = str(t_line.product_id)
            line_form.quoted_price.data = t_line.default_quoted_price
            line_form.quantity.data = t_line.default_quantity
    else:
        flash("The selected template has no line items.", "warning")
    
    # Optionally, flash a message about the template
    flash(f"Loaded template: {template.template_name} (Created on {template.created_date.strftime('%Y-%m-%d')})", "info")
    
    # Render the create_po page with the updated form
    return render_template('create_po.html', form=form, products=products)

# Add Vendor (via modal or separate page)
@app.route('/add_vendor', methods=['GET', 'POST'])
def add_vendor():
    if request.method == 'POST':
        name = request.form.get('name')
        contact_details = request.form.get('contact_details')
        telephone = request.form.get('telephone')
        address = request.form.get('address')
        if not name:
            flash("Vendor name is required.", "danger")
            return redirect(request.referrer)
        new_vendor = Supplier(name=name, contact_details=contact_details,
                              telephone=telephone, address=address)
        db.session.add(new_vendor)
        db.session.commit()
        flash("Vendor added successfully!", "success")
        return redirect(request.referrer)
    else:
        return render_template('add_vendor.html')

# Add Product (via modal or separate page)
@app.route('/add_product', methods=['GET', 'POST'])
def add_product():
    if request.method == 'POST':
        hpart = request.form.get('hpart')
        name = request.form.get('name')
        try:
            standard_cost = float(request.form.get('standard_cost'))
        except (TypeError, ValueError):
            flash("Standard cost must be a number.", "danger")
            return redirect(request.referrer)
        vendor_serial_number = request.form.get('vendor_serial_number')
        if not hpart or not name:
            flash("HPart and Product Name are required.", "danger")
            return redirect(request.referrer)
        new_product = Product(hpart=hpart, name=name, standard_cost=standard_cost,
                              vendor_serial_number=vendor_serial_number)
        db.session.add(new_product)
        db.session.commit()
        flash("Product added successfully!", "success")
        return redirect(request.referrer)
    else:
        return render_template('add_product.html')

# Bulk Upload Suppliers
@app.route('/upload_suppliers', methods=['GET', 'POST'])
def upload_suppliers():
    if request.method == 'POST':
        file = request.files.get('file')
        if not file:
            flash("No file selected!", "danger")
            return redirect(request.url)
        filename = file.filename.lower()
        try:
            if filename.endswith('.csv'):
                df = pd.read_csv(file)
            elif filename.endswith('.xlsx'):
                df = pd.read_excel(file)
            else:
                flash("Unsupported file format", "danger")
                return redirect(request.url)
        except Exception as e:
            flash(f"Error reading file: {e}", "danger")
            return redirect(request.url)
        for _, row in df.iterrows():
            new_supplier = Supplier(
                name=row['name'],
                contact_details=row.get('contact_details', ''),
                telephone=row.get('telephone', ''),
                address=row.get('address', '')
            )
            db.session.add(new_supplier)
        db.session.commit()
        flash("Suppliers uploaded successfully!", "success")
        return redirect(url_for('index'))
    return render_template('upload_suppliers.html')

# Bulk Upload Products
@app.route('/upload_products', methods=['GET', 'POST'])
def upload_products():
    if request.method == 'POST':
        file = request.files.get('file')
        if not file:
            flash("No file selected!", "danger")
            return redirect(request.url)
        filename = file.filename.lower()
        try:
            if filename.endswith('.csv'):
                df = pd.read_csv(file)
            elif filename.endswith('.xlsx'):
                df = pd.read_excel(file)
            else:
                flash("Unsupported file format", "danger")
                return redirect(request.url)
        except Exception as e:
            flash(f"Error reading file: {e}", "danger")
            return redirect(request.url)
        for _, row in df.iterrows():
            new_product = Product(
                hpart=row['hpart'],
                name=row['name'],
                standard_cost=row['standard_cost'],
                vendor_serial_number=row.get('vendor_serial_number', '')
            )
            db.session.add(new_product)
        db.session.commit()
        flash("Products uploaded successfully!", "success")
        return redirect(url_for('index'))
    return render_template('upload_products.html')

@app.route('/po_history')
def po_history():
    # Get all purchase orders, ordered by date descending
    orders = PurchaseOrder.query.order_by(PurchaseOrder.po_date.desc()).all()
    return render_template('po_history.html', orders=orders)

@app.route('/vendor_stats')
def vendor_stats():
    # For example, count how many orders per vendor and sum of order totals
    from sqlalchemy import func
    stats = db.session.query(
        Supplier,
        func.count(PurchaseOrder.id).label('po_count')
    ).join(PurchaseOrder, Supplier.id == PurchaseOrder.supplier_id)\
     .group_by(Supplier.id).all()
    return render_template('vendor_stats.html', stats=stats)

@app.route('/product_stats')
def product_stats():
    # For example, count how many POs include each product
    from sqlalchemy import func
    stats = db.session.query(
        Product,
        func.count(POLine.id).label('order_count'),
        func.sum(POLine.quantity).label('total_quantity')
    ).join(POLine, Product.id == POLine.product_id)\
     .group_by(Product.id).all()
    return render_template('product_stats.html', stats=stats)

@app.route('/upload_po', methods=['GET', 'POST'])
def upload_po():
    flash("Bulk upload for Purchase Orders is not yet implemented.", "info")
    return redirect(url_for('index'))

if __name__ == '__main__':
    if not os.path.exists(app.config['UPLOAD_FOLDER']):
        os.makedirs(app.config['UPLOAD_FOLDER'])
    app.run(debug=True, host='0.0.0.0')

