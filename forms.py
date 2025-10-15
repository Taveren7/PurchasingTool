from flask_wtf import FlaskForm
from wtforms import FloatField, IntegerField, DateField, SelectField, FieldList, FormField, StringField, SubmitField
from wtforms.validators import DataRequired
from datetime import date

class POLineForm(FlaskForm):
    # Disable CSRF for this subform
    class Meta:
        csrf = False

    product = SelectField('Product', choices=[], validators=[DataRequired()])
    quoted_price = FloatField('Quoted Price', validators=[DataRequired()])
    quantity = IntegerField('Quantity', validators=[DataRequired()])

class PurchaseOrderForm(FlaskForm):
    supplier = SelectField('Supplier', choices=[], validators=[DataRequired()])
    po_date = DateField('PO Date', format='%Y-%m-%d', default=date.today, validators=[DataRequired()])
    delivery_date = DateField('Delivery Date', format='%Y-%m-%d', validators=[DataRequired()])
    line_items = FieldList(FormField(POLineForm), min_entries=1)
    # Main form still has CSRF enabled by default
    submit = SubmitField('Create Purchase Order')
    save_template = SubmitField('Save as Template')

class VendorForm(FlaskForm):
    name = StringField('Vendor Name', validators=[DataRequired()])
    contact_details = StringField('Contact Details')
    telephone = StringField('Telephone')
    address = StringField('Address')
    submit = SubmitField('Add Vendor')

class ProductForm(FlaskForm):
    hpart = StringField('HPart (Unique Code)', validators=[DataRequired()])
    name = StringField('Product Name', validators=[DataRequired()])
    standard_cost = FloatField('Standard Cost', validators=[DataRequired()])
    vendor_serial_number = StringField('Vendor Serial Number')
    submit = SubmitField('Add Product')
