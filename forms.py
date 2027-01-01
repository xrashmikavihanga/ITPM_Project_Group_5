from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, BooleanField, SubmitField
from wtforms.validators import DataRequired as Req, Email, Length, EqualTo, Regexp, Optional

strip = lambda v: v.strip() if v else v
NAME = [Req(), Length(max=120)]
MAIL = [Req(), Email(), Length(max=190)]
PHONE = [Req(), Regexp(r"^\+?[0-9 ]{9,19}$", message="Enter 9 to 19 digits, spaces allowed.")]
ADDRESS = [Req(), Length(max=255)]

class LoginForm(FlaskForm):
    email = StringField("Email", MAIL, filters=[strip])
    password = PasswordField("Password", [Req(), Length(max=128)])
    submit = SubmitField("Log in")
class DetailsForm(FlaskForm):
    full_name = StringField("Full name", NAME, filters=[strip])
    email = StringField("Email", MAIL, filters=[strip])
    phone = StringField("Phone number", PHONE, filters=[strip])
    address = StringField("Address", ADDRESS, filters=[strip])
class RegisterForm(DetailsForm):
    password = PasswordField("Password", [Req(), Length(min=8, max=128)])
    confirm = PasswordField("Confirm password", [Req(), EqualTo("password", "Passwords must match.")])
    submit = SubmitField("Create account")
class ProfileForm(DetailsForm):
    current_password = PasswordField("Current password (needed to change email or password)", [Length(max=128)])
    new_password = PasswordField("New password (leave blank to keep)", [Optional(), Length(min=8, max=128)])
    confirm = PasswordField("Confirm new password", [EqualTo("new_password", "Passwords must match.")])
    submit = SubmitField("Save changes")
