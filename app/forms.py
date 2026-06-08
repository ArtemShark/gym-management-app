from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, SubmitField, SelectField, IntegerField, DateTimeLocalField
from wtforms.validators import DataRequired, Length, EqualTo, Optional, ValidationError, NumberRange, Email
import re

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")

NAME_RE = re.compile(r"^[A-Za-zÀ-ÖØ-öø-ÿ][A-Za-zÀ-ÖØ-öø-ÿ' -]*$")

PHONE_RE = re.compile(r"^\+?\d{7,20}$")

def validate_human_name(form, field):
    value = (field.data or "").strip()
    if not value:
        return
    if not NAME_RE.match(value):
        raise ValidationError("Only letters, spaces, apostrophes, and hyphens are allowed.")

def validate_phone_e164ish(form, field):
    value = (field.data or "").strip()
    if not value:
        return
    if not PHONE_RE.match(value):
        raise ValidationError("Phone must contain only digits with an optional leading + (7–20 total).")

def validate_email_basic(form, field):
    if not EMAIL_RE.match(field.data or ""):
        raise ValidationError("Please enter a valid email.")


class LoginForm(FlaskForm):
    email = StringField("Email", validators=[DataRequired(), Length(max=120)])
    password = PasswordField("Password", validators=[DataRequired()])
    submit = SubmitField("Sign In")

    def validate_email(self, field):
        validate_email_basic(self, field)


class RegisterForm(FlaskForm):
    name = StringField(
        "Full name",
        validators=[DataRequired(), Length(min=2, max=80), validate_human_name],
    )
    email = StringField("Email", validators=[DataRequired(), Length(max=120)])
    password = PasswordField("Password", validators=[DataRequired(), Length(min=6)])
    confirm = PasswordField("Confirm", validators=[DataRequired(), EqualTo("password")])
    role = SelectField("Role", choices=[("client", "Client"), ("trainer", "Trainer")])
    submit = SubmitField("Create account")

    def validate_email(self, field):
        validate_email_basic(self, field)


class RequestResetForm(FlaskForm):
    email = StringField("Email", validators=[DataRequired(), Length(max=120)])
    submit = SubmitField("Send reset link")

    def validate_email(self, field):
        validate_email_basic(self, field)


class ResetPasswordForm(FlaskForm):
    password = PasswordField("New password", validators=[DataRequired(), Length(min=6)])
    confirm = PasswordField("Confirm", validators=[DataRequired(), EqualTo("password")])
    submit = SubmitField("Reset password")


class ClientForm(FlaskForm):
    full_name = StringField(
        "Full name",
        validators=[DataRequired(), Length(min=2, max=120), validate_human_name],
    )
    email = StringField("Email", validators=[DataRequired(), Length(max=120)])
    phone = StringField(
        "Phone",
        validators=[Optional(), Length(min=7, max=20), validate_phone_e164ish],
    )
    password = PasswordField("Password", validators=[Optional(), Length(min=6)])
    confirm = PasswordField("Confirm", validators=[Optional(), EqualTo("password")])
    submit = SubmitField("Save")

    def validate_email(self, field):
        validate_email_basic(self, field)


class TrainerForm(FlaskForm):
    full_name = StringField(
        "Full name",
        validators=[DataRequired(), Length(min=2, max=120), validate_human_name],
    )
    email = StringField("Email", validators=[DataRequired(), Length(max=120)])
    specialty = StringField("Specialty", validators=[Optional(), Length(max=120)])
    password = PasswordField("Password", validators=[Optional(), Length(min=6)])
    confirm = PasswordField("Confirm", validators=[Optional(), EqualTo("password")])
    submit = SubmitField("Save")

    def validate_email(self, field):
        validate_email_basic(self, field)


class SessionForm(FlaskForm):
    title = StringField("Title", validators=[DataRequired(), Length(min=2, max=120)])
    starts_at = DateTimeLocalField("Starts at", format="%Y-%m-%dT%H:%M", validators=[DataRequired()])
    duration_min = IntegerField("Duration (minutes)", validators=[DataRequired(), NumberRange(min=10, max=300)])
    capacity = IntegerField("Capacity", validators=[DataRequired(), NumberRange(min=1, max=1000)])
    trainer_id = SelectField("Trainer", coerce=int, validators=[DataRequired()])
    submit = SubmitField("Save")

    def validate_starts_at(self, field):
        from datetime import datetime
        if field.data is None:
            return
        if field.data < datetime.now():
            raise ValidationError("Start time cannot be in the past.")


class ProfileForm(FlaskForm):
    name = StringField(
        "Name",
        validators=[DataRequired(), Length(min=2, max=80), validate_human_name],
    )
    email = StringField("Email", validators=[Email()])
    specialty = StringField("Specialty", validators=[Optional(), Length(max=120)])  
    phone = StringField(
        "Phone",
        validators=[Optional(), Length(min=7, max=20), validate_phone_e164ish],      
    )
    password = PasswordField("New password", validators=[Optional(), Length(min=6)])
    confirm = PasswordField("Confirm", validators=[Optional(), EqualTo("password")])
    submit = SubmitField("Update")

    def validate_email(self, field):
        validate_email_basic(self, field)
