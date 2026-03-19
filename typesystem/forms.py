try:
    import jinja2
    import markupsafe
except ImportError:  # pragma: no cover
    jinja2 = None  # type: ignore

import typing

from typesystem.fields import Boolean, Choice, Field, Object, String
from typesystem.schemas import Schema


class Form:
    FORMAT_TO_INPUTTYPE = {'color': 'color', 'datetime': 'datetime-local',
        'date': 'date', 'email': 'email', 'hidden': 'hidden', 'month':
        'month', 'number': 'number', 'password': 'password', 'range':
        'range', 'search': 'search', 'tel': 'tel', 'text': 'text', 'time':
        'time', 'url': 'url', 'week': 'week'}

    def __init__(self, *, env: 'jinja2.Environment', schema: Schema, values:
        typing.Dict[str, typing.Any]=None) ->None:
        self.env = env
        self.schema = schema
        self.values = values or {}
        self._errors = {}
        self._validated_data = None

    def validate(self, data: dict=None) ->None:
        if data is None:
            data = self.values
        try:
            self._validated_data = self.schema.validate(data)
            self._errors = {}
        except Exception as e:
            self._errors = e
            self._validated_data = None

    @property
    def is_valid(self) ->bool:
        return len(self._errors) == 0

    @property
    def validated_data(self) ->typing.Any:
        return self._validated_data

    def render_fields(self) ->str:
        fields_html = []
        for field_name, field in self.schema.fields.items():
            value = self.values.get(field_name) if self.values else None
            error = self._errors.get(field_name) if self._errors else None
            fields_html.append(self.render_field(
                field_name=field_name,
                field=field,
                value=value,
                error=error
            ))
        return "".join(fields_html)

    def render_field(self, *, field_name: str, field: Field, value: typing.
        Any=None, error: str=None) ->str:
        template_name = self.template_for_field(field)
        input_type = self.input_type_for_field(field)
        
        # Get choices for Choice fields
        choices = None
        if isinstance(field, Choice):
            choices = field.choices
        
        template = self.env.get_template(template_name)
        return template.render(
            field_name=field_name,
            field=field,
            value=value,
            error=error,
            input_type=input_type,
            choices=choices
        )

    def template_for_field(self, field: Field) ->str:
        if isinstance(field, Boolean):
            return "checkbox.html"
        elif isinstance(field, Choice):
            return "select.html"
        elif isinstance(field, String):
            return "input.html"
        elif isinstance(field, Object):
            return "textarea.html"
        else:
            return "input.html"

    def input_type_for_field(self, field: Field) ->str:
        if isinstance(field, Boolean):
            return "checkbox"
        elif isinstance(field, String):
            format = getattr(field, 'format', None)
            if format and format in self.FORMAT_TO_INPUTTYPE:
                return self.FORMAT_TO_INPUTTYPE[format]
            return "text"
        return "text"

    def __str__(self) ->str:
        return self.render_fields()

    def __html__(self) ->'markupsafe.Markup':
        import markupsafe
        return markupsafe.Markup(self.render_fields())


class Jinja2Forms:
    def __init__(self, *, directory: str = None, package: str = None) -> None:
        assert jinja2 is not None, "jinja2 must be installed to use Jinja2Forms."
        assert (
            directory is not None or package is not None
        ), "Either 'directory' or 'package' must be specified."
        self.env = self.load_template_env(directory=directory, package=package)

    def load_template_env(
        self, *, directory: str = None, package: str = None
    ) -> "jinja2.Environment":
        if directory is not None and package is None:
            loader: jinja2.BaseLoader = jinja2.FileSystemLoader(directory)
        elif directory is None and package is not None:
            loader = jinja2.PackageLoader(package, "templates")
        else:
            assert directory is not None
            assert package is not None
            loader = jinja2.ChoiceLoader(
                [
                    jinja2.FileSystemLoader(directory),
                    jinja2.PackageLoader(package, "templates"),
                ]
            )
        return jinja2.Environment(loader=loader, autoescape=True)

    def create_form(
        self, schema: Schema, values: typing.Dict[str, typing.Any] = None
    ) -> Form:
        return Form(env=self.env, schema=schema, values=values)
