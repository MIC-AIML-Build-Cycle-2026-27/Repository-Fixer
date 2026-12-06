from markupsafe import Markup


def render_bio(user):
    return Markup("<p>" + user.bio + "</p>")
