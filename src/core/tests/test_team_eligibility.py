""" Tests for team eligibility: the team_eligibility management command, the
    eligibility GraphQL query and the (staff-only) Eligibility page.
"""
import json
from datetime import date, timedelta
from io import StringIO

from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase
from django.urls import reverse

from competitions.models import Season
from core.models import CshcUser, TeamGender
from matches.models import Appearance, FixtureType, Match
from members.models import Member
from opposition.models import Club, Team
from teams.models import ClubTeam


class EligibilityTestData(TestCase):
    """ Shared fixtures: a season of matches for three players. """

    @classmethod
    def setUpTestData(cls):
        today = date.today()
        cls.past = today - timedelta(days=7)
        cls.future = today + timedelta(days=7)
        cls.season = Season.objects.create(
            start=today - timedelta(days=100), end=today + timedelta(days=100), slug='this-season')
        cls.other_season = Season.objects.create(
            start=today - timedelta(days=500), end=today - timedelta(days=400), slug='last-season')

        def team(short_name, gender, ordinal, position, active=True):
            return ClubTeam.objects.create(short_name=short_name, long_name=short_name,
                                           gender=gender, ordinal=ordinal, position=position,
                                           active=active)

        cls.m1 = team('M1', TeamGender.Mens, 'T1', 1)
        cls.m2 = team('M2', TeamGender.Mens, 'T2', 2)
        cls.m3 = team('M3', TeamGender.Mens, 'T3', 3)
        cls.m4 = team('M4', TeamGender.Mens, 'T4', 4)
        cls.m5 = team('M5', TeamGender.Mens, 'T5', 5, active=False)
        cls.l3 = team('L3', TeamGender.Ladies, 'T3', 23)
        cls.mv = team('MV', TeamGender.Mens, 'TMVets', 41)

        club = Club.objects.create(name='Opposition', slug='opposition')
        cls.opp = Team.objects.create(club=club, name='Opposition 1', short_name='Opp 1',
                                      gender=TeamGender.Mens, slug='opposition-1')

        cls.alice = Member.objects.create(first_name='Alice', last_name='Able')
        cls.bob = Member.objects.create(first_name='Bob', last_name='Baker')
        cls.carl = Member.objects.create(first_name='Carl', known_as='', last_name='Cole')

        # Alice: one M2, one M3 -> exactly 50%, highest side M2
        cls.play(cls.alice, cls.m2)
        cls.play(cls.alice, cls.m3)
        # Bob: two M1, one M4 -> 33%, highest side M1
        cls.play(cls.bob, cls.m1)
        cls.play(cls.bob, cls.m1)
        cls.play(cls.bob, cls.m4)
        # Carl: one M3 counts; friendly, cup, Vets, ladies, future and other-season
        # matches are ignored
        cls.play(cls.carl, cls.m3)
        cls.play(cls.carl, cls.m1, fixture_type=FixtureType.Friendly)
        cls.play(cls.carl, cls.m1, fixture_type=FixtureType.Cup)
        cls.play(cls.carl, cls.mv)
        cls.play(cls.carl, cls.l3)
        cls.play(cls.carl, cls.m1, match_date=cls.future)
        cls.play(cls.carl, cls.m1, season=cls.other_season,
                 match_date=cls.other_season.start + timedelta(days=1))

    @classmethod
    def play(cls, member, team, season=None, match_date=None, fixture_type=FixtureType.League):
        match = Match.objects.create(our_team=team, opp_team=cls.opp, fixture_type=fixture_type,
                                     date=match_date or cls.past, season=season or cls.season)
        Appearance.objects.create(member=member, match=match)


class TeamEligibilityCommandTests(EligibilityTestData):
    def run_command(self, *args):
        out = StringIO()
        call_command('team_eligibility', *args, '--season', 'this-season', stdout=out)
        return out.getvalue().splitlines()

    def player_lines(self, lines):
        """ Returns the table rows, split into columns (the player name is two words). """
        rows = []
        for line in lines[4:]:
            parts = line.split()
            rows.append([' '.join(parts[:2])] + parts[2:])
        return rows

    def test_lists_all_players_sorted_by_highest_side(self):
        lines = self.run_command('M3')
        self.assertEqual(lines[0], 'M3 or lower appearances, season this-season: 3 players')
        self.assertEqual(self.player_lines(lines), [
            ['Bob Baker', 'M1', '3', '1', '33', 'No'],
            ['Alice Able', 'M2', '2', '1', '50', 'Yes'],
            ['Carl Cole', 'M3', '1', '1', '100', 'Yes'],
        ])

    def test_eligible_only_filters_out_ineligible_players(self):
        lines = self.run_command('m3', '--eligible-only')
        self.assertEqual(lines[0], 'M3 or lower appearances, season this-season '
                                   '(eligible players only): 2 players')
        self.assertEqual([row[0] for row in self.player_lines(lines)], ['Alice Able', 'Carl Cole'])

    def test_percentage_is_relative_to_given_team(self):
        rows = self.player_lines(self.run_command('M4'))
        self.assertEqual(rows[0], ['Bob Baker', 'M1', '3', '1', '33', 'No'])
        self.assertEqual(rows[1], ['Alice Able', 'M2', '2', '0', '0', 'No'])

    def test_min_team_excludes_players_who_only_played_lower(self):
        lines = self.run_command('M3', '--min-team', 'M2')
        self.assertEqual(lines[0], 'M3 or lower appearances, season this-season '
                                   '(played for M2 or above): 2 players')
        self.assertEqual([row[0] for row in self.player_lines(lines)], ['Bob Baker', 'Alice Able'])

    def test_max_team_excludes_players_who_played_higher(self):
        lines = self.run_command('M3', '--max-team', 'M2')
        self.assertEqual(lines[0], 'M3 or lower appearances, season this-season '
                                   '(highest side M2 or below): 2 players')
        self.assertEqual([row[0] for row in self.player_lines(lines)], ['Alice Able', 'Carl Cole'])

    def test_min_and_max_team_together(self):
        lines = self.run_command('M3', '--min-team', 'M2', '--max-team', 'M2', '--eligible-only')
        self.assertEqual([row[0] for row in self.player_lines(lines)], ['Alice Able'])

    def test_max_team_must_be_same_gender(self):
        with self.assertRaisesMessage(CommandError, 'M3 and L3 are not the same gender.'):
            self.run_command('M3', '--max-team', 'L3')

    def test_min_team_must_be_same_gender(self):
        with self.assertRaisesMessage(CommandError, 'M3 and L3 are not the same gender.'):
            self.run_command('M3', '--min-team', 'L3')

    def test_unknown_team(self):
        with self.assertRaisesMessage(CommandError, 'Unknown team "X9"'):
            self.run_command('X9')

    def test_non_regular_team(self):
        with self.assertRaisesMessage(CommandError, 'MV is not a regular numbered side.'):
            self.run_command('MV')

    def test_unknown_season(self):
        with self.assertRaisesMessage(CommandError, 'Unknown season "nope"'):
            call_command('team_eligibility', 'M3', '--season', 'nope', stdout=StringIO())


ELIGIBILITY_QUERY = """
query ($team: String!, $minTeam: String, $maxTeam: String) {
  eligibility(team: $team, minTeam: $minTeam, maxTeam: $maxTeam) {
    firstName lastName highestTeam totalApps teamApps teamOrLowerApps percentage eligible
  }
}
"""


def make_user(email, is_staff=False):
    return CshcUser.objects.create_user(email=email, password='pw', is_staff=is_staff,
                                        first_name='Test', last_name='User')


class EligibilityGraphQLTests(EligibilityTestData):

    def query(self, **variables):
        response = self.client.post('/graphql', json.dumps({
            'query': ELIGIBILITY_QUERY, 'variables': variables,
        }), content_type='application/json')
        return response.json()

    def test_anonymous_user_is_refused(self):
        result = self.query(team='M3')
        self.assertIsNone(result['data']['eligibility'])
        self.assertIn('permission', result['errors'][0]['message'])

    def test_non_staff_user_is_refused(self):
        self.client.force_login(make_user('member@example.com'))
        result = self.query(team='M3')
        self.assertIsNone(result['data']['eligibility'])

    def test_staff_user_gets_results(self):
        self.client.force_login(make_user('staff@example.com', is_staff=True))
        result = self.query(team='M3', minTeam='M2')
        self.assertNotIn('errors', result)
        self.assertEqual(result['data']['eligibility'], [
            {'firstName': 'Bob', 'lastName': 'Baker', 'highestTeam': 'M1', 'totalApps': 3,
             'teamApps': 0, 'teamOrLowerApps': 1, 'percentage': 100.0 / 3, 'eligible': False},
            {'firstName': 'Alice', 'lastName': 'Able', 'highestTeam': 'M2', 'totalApps': 2,
             'teamApps': 1, 'teamOrLowerApps': 1, 'percentage': 50.0, 'eligible': True},
        ])

    def test_team_apps_counts_only_the_team_itself(self):
        self.client.force_login(make_user('staff@example.com', is_staff=True))
        result = self.query(team='M4')
        apps = {r['lastName']: r['teamApps'] for r in result['data']['eligibility']}
        # Bob played once for M4; Alice and Carl only played higher (M2/M3)
        self.assertEqual(apps, {'Baker': 1, 'Able': 0, 'Cole': 0})

    def test_staff_user_max_team(self):
        self.client.force_login(make_user('staff@example.com', is_staff=True))
        result = self.query(team='M3', maxTeam='M2')
        self.assertEqual([r['lastName'] for r in result['data']['eligibility']], ['Able', 'Cole'])

    def test_staff_user_invalid_team(self):
        self.client.force_login(make_user('staff@example.com', is_staff=True))
        result = self.query(team='MV')
        self.assertEqual(result['errors'][0]['message'], 'MV is not a regular numbered side.')


class EligibilityPageTests(EligibilityTestData):

    def test_anonymous_user_is_redirected_to_login(self):
        response = self.client.get(reverse('eligibility'))
        self.assertEqual(response.status_code, 302)
        self.assertIn('login', response['Location'])

    def test_non_staff_user_is_forbidden(self):
        self.client.force_login(make_user('member@example.com'))
        response = self.client.get(reverse('eligibility'))
        self.assertEqual(response.status_code, 403)
        self.assertNotContains(response, 'Player Eligibility</a>', status_code=403)

    def test_staff_user_sees_page_and_nav_link(self):
        self.client.force_login(make_user('staff@example.com', is_staff=True))
        response = self.client.get(reverse('eligibility'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, '<title>', count=1)
        self.assertContains(response, '| Player Eligibility</title>')
        self.assertContains(
            response, 'href="{}" class="nav-link">Player Eligibility</a>'.format(reverse('eligibility')))
        self.assertContains(response, 'this season (this-season)')
        props = response.context['props']
        self.assertEqual(sorted(props), ['teams'])
        # Inactive sides (M5) and non-regular sides (MV) aren't offered
        self.assertEqual([t['short_name'] for t in props['teams']], ['M1', 'M2', 'M3', 'M4', 'L3'])

    def test_nav_link_hidden_from_non_staff(self):
        self.client.force_login(make_user('member@example.com'))
        response = self.client.get(reverse('stats'))
        self.assertNotContains(response, 'href="{}"'.format(reverse('eligibility')))
