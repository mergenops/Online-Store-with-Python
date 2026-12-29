import click
from flask.cli import with_appcontext

from online_store.database import get_db
from online_store.errors import NotFound
from online_store.users import service


@click.command("promote-admin")
@click.argument("username")
@with_appcontext
def promote_admin(username: str) -> None:
    """Give the admin role to an existing user."""
    try:
        service.promote(get_db(), username)
    except NotFound as error:
        raise click.ClickException(error.detail) from error
    click.echo(f"{username} is now an admin.")
