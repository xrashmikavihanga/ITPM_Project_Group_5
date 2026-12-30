from flask_wtf import FlaskForm
from wtforms import StringField, TextAreaField, DecimalField, IntegerField, SelectField, DateField, TimeField, SubmitField
from wtforms.validators import InputRequired as Req, Length, NumberRange
from forms import NAME, PHONE, ADDRESS, strip

def text(label, size): return StringField(label, [Req(), Length(max=size)], filters=[strip])

def number(label, low, high): return IntegerField(label, [Req(), NumberRange(low, high)])

def choice(label, *values): return SelectField(label, choices=list(values))

class CustomerForm(FlaskForm):
    full_name, phone = StringField("Full name", NAME), StringField("Phone number", PHONE)
    address = StringField("Address", ADDRESS)
    submit = SubmitField("Save customer")
class VehicleForm(FlaskForm):

    brand, model = text("Brand", 60), text("Model", 60)
    year, mileage = number("Year", 1950, 2100), number("Mileage (km)", 0, 3000000)
    registration_number = text("Registration number", 20)
    fuel_type = choice("Fuel type", "Petrol", "Diesel", "Hybrid", "Electric")
    transmission = choice("Transmission", "Manual", "Automatic")
    category = text("Category", 30)
    driving_pattern = choice("Driving pattern", "City", "Highway", "Mixed")
    submit = SubmitField("Save vehicle")

class PackageForm(FlaskForm):
    name = text("Name", 100)
    description = TextAreaField("Description", [Req(), Length(max=2000)])
    included = TextAreaField("Included services (one per line)", [Length(max=2000)])
    price = DecimalField("Price (LKR)", [Req(), NumberRange(0, 99999999)])
    duration_minutes = number("Duration (minutes)", 5, 720)
    submit = SubmitField("Save service")

class SlotForm(FlaskForm):
    center_id = SelectField("Service center", coerce=int)
    slot_date = DateField("Date", [Req()])
    start_time, end_time = TimeField("Opens", [Req()]), TimeField("Closes", [Req()])
    submit = SubmitField("Add slot")
