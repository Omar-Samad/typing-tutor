"""Frontend entry point. Adds HTML routes to a new application instance."""
from pathlib import Path
from flask import redirect, render_template, session, abort, make_response
from app import create_app
from app.database import get_db
from app.config import HOST, PORT, check_server_port

NAV = [('dashboard', 'Home'), ('learning', 'Learning'), ('practice', 'Practice'),
       ('progress', 'Progress'), ('leaderboard', 'Leaderboard')]


def create_site(config=None):
    app = create_app(config)
    # Local edits to templates must stay in sync with the JS served from disk.
    app.jinja_env.auto_reload = True
    templates = Path(app.template_folder)

    def screen(page, lesson_id=None):
        user = None
        if 'user_id' in session:
            user = get_db().execute('SELECT username FROM users WHERE id=?',
                                    (session['user_id'],)).fetchone()
        if not user and page not in ('landing', 'login', 'register'):
            return redirect('/login')
        if user and page in ('landing', 'login', 'register'):
            return redirect('/dashboard')
        if lesson_id is not None and not 1 <= lesson_id <= 120:
            abort(404)
        links = [(s, title) for s, title in NAV if (templates / (s + '.html')).is_file()]
        response = make_response(render_template(
            page + '.html', account=user and user['username'], page=page,
            lesson_id=lesson_id, links=links))
        response.cache_control.no_store = True
        return response

    app.view_functions['index'] = lambda: screen('landing')
    for name in ['login', 'register', *[s for s, _ in NAV]]:
        if (templates / (name + '.html')).is_file():
            app.add_url_rule('/' + name, name, screen, defaults={'page': name})
    if (templates / 'exercise.html').is_file():
        app.add_url_rule('/learning/<int:lesson_id>', 'exercise', screen,
                         defaults={'page': 'exercise'})
    return app


if __name__ == '__main__':
    check_server_port()
    create_site().run(host=HOST, port=PORT, debug=False, load_dotenv=False)
