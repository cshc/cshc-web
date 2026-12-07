""" Management command that reports, for a given club team, what percentage of each
    player's appearances in a season were for that team or a lower side.

    Only league match appearances for regular numbered sides (e.g. M1-M7 or L1-L7) of the
    same gender as the given team are counted. Friendlies, cup matches, and Vets, Indoor and
    Mixed appearances are ignored.

    Players are listed in order of the highest side they have played for in the season,
    then by number of appearances.

    The same information is available on the website's (staff-only) Eligibility stats page.

    Usage:
    python manage.py team_eligibility <team>

    Arguments:
    <team> : The short name of the team, e.g. M3.

    Optional arguments:
    --season <slug> : The season to report on, e.g. 2025-2026. Defaults to the current season.
    --min-team <team> : Only list players whose highest side this season is this team or above.
    --max-team <team> : Only list players whose highest side this season is this team or below.
    --eligible-only : Only list players who have played 50% or more of their matches for the
                      given team or a lower side.
"""

from django.core.management.base import BaseCommand, CommandError

from competitions.models import Season
from matches.eligibility import EligibilityError, get_eligibility, get_regular_team


class Command(BaseCommand):
    help = (
        "Lists each player's percentage of appearances this season for the given team "
        "or a lower side."
    )

    def add_arguments(self, parser):
        parser.add_argument(
            'team',
            help='The short name of the team, e.g. M3.',
        )
        parser.add_argument(
            '--season',
            dest='season',
            help='The season slug, e.g. 2025-2026. Defaults to the current season.',
        )
        parser.add_argument(
            '--min-team',
            dest='min_team',
            help="Only list players whose highest side this season is this team or above, e.g. M4.",
        )
        parser.add_argument(
            '--max-team',
            dest='max_team',
            help="Only list players whose highest side this season is this team or below, e.g. M2.",
        )
        parser.add_argument(
            '--eligible-only',
            action='store_true',
            dest='eligible_only',
            help='Only list players who have played 50%% or more for the team or a lower side.',
        )

    def handle(self, *args, **options):
        try:
            team = get_regular_team(options['team'])
            min_team = get_regular_team(options['min_team']) if options['min_team'] else None
            max_team = get_regular_team(options['max_team']) if options['max_team'] else None
            season = self.get_season(options['season'])
            rows = get_eligibility(team, season, min_team, max_team)
        except EligibilityError as ex:
            raise CommandError(str(ex))

        if options['eligible_only']:
            rows = [row for row in rows if row['eligible']]

        self.write_report(team, season, min_team, max_team, rows, options['eligible_only'])

    def get_season(self, slug):
        if not slug:
            return Season.current()
        try:
            return Season.objects.get(slug=slug)
        except Season.DoesNotExist:
            raise CommandError('Unknown season "{}".'.format(slug))

    def write_report(self, team, season, min_team, max_team, rows, eligible_only):
        qualifiers = []
        if min_team is not None:
            qualifiers.append('played for {} or above'.format(min_team.short_name))
        if max_team is not None:
            qualifiers.append('highest side {} or below'.format(max_team.short_name))
        if eligible_only:
            qualifiers.append('eligible players only')
        self.stdout.write('{} or lower appearances, season {}{}: {} players'.format(
            team.short_name, season.slug,
            ' ({})'.format('; '.join(qualifiers)) if qualifiers else '', len(rows)))

        if not rows:
            return

        names = [r['member'].full_name() for r in rows]
        name_width = max(len('Player'), max(len(n) for n in names))
        lower_heading = '{}-or-lower'.format(team.short_name)
        header = '{:<{w}}  {:<7}  {:>4}  {:>{lw}}  {:>4}  {}'.format(
            'Player', 'Highest', 'Apps', lower_heading, '%', 'Eligible',
            w=name_width, lw=len(lower_heading))
        self.stdout.write('')
        self.stdout.write(header)
        self.stdout.write('-' * len(header))

        for name, r in zip(names, rows):
            self.stdout.write('{:<{w}}  {:<7}  {:>4}  {:>{lw}}  {:>4.0f}  {}'.format(
                name, r['highest_team'].short_name, r['total'], r['team_or_lower'],
                r['pct'], 'Yes' if r['eligible'] else 'No',
                w=name_width, lw=len(lower_heading)))
