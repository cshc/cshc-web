""" Tests for member participation: the memberParticipation GraphQL query and the (public)
    Member Participation page.
"""
import codecs
import json
from datetime import date, timedelta

from django.test import TestCase
from django.urls import reverse

from competitions.models import Season
from core.models import CshcUser, Gender, TeamGender
from matches.models import Appearance, FixtureType, Match
from members.models import Member
from members.participation import get_participation
from opposition.models import Club, Team
from teams.models import ClubTeam


class ParticipationTestData(TestCase):
    """ Shared fixtures: two seasons of matches for three members. """

    @classmethod
    def setUpTestData(cls):
        today = date.today()
        cls.season = Season.objects.create(
            start=today - timedelta(days=100), end=today + timedelta(days=100), slug='this-season')
        cls.other_season = Season.objects.create(
            start=today - timedelta(days=500), end=today - timedelta(days=400), slug='last-season')

        def team(short_name, gender, ordinal, position):
            return ClubTeam.objects.create(short_name=short_name, long_name=short_name,
                                           slug=short_name.lower(), gender=gender,
                                           ordinal=ordinal, position=position)

        cls.m1 = team('M1', TeamGender.Mens, 'T1', 1)
        cls.m2 = team('M2', TeamGender.Mens, 'T2', 2)
        cls.l1 = team('L1', TeamGender.Ladies, 'T1', 21)
        cls.mixed = team('Mixed', TeamGender.Mixed, 'TOther', 51)

        club = Club.objects.create(name='Opposition', slug='opposition')
        cls.opp = Team.objects.create(club=club, name='Opposition 1', short_name='Opp 1',
                                      gender=TeamGender.Mens, slug='opposition-1')

        cls.alice = Member.objects.create(first_name='Alice', last_name='Able', gender=Gender.Female)
        cls.bob = Member.objects.create(first_name='Bob', last_name='Baker', gender=Gender.Male)
        cls.carl = Member.objects.create(first_name='Carl', known_as='Charlie', last_name='Cole',
                                         gender=Gender.Male)

        # This season: Bob 2 x M1 (one a cup match), 1 x M2, 1 x Mixed; Carl 1 x M2;
        # Alice 1 x L1, 1 x Mixed (a friendly)
        cls.play(cls.bob, cls.m1)
        cls.play(cls.bob, cls.m1, fixture_type=FixtureType.Cup)
        cls.play(cls.bob, cls.m2)
        cls.play(cls.bob, cls.mixed)
        cls.play(cls.carl, cls.m2)
        cls.play(cls.alice, cls.l1)
        cls.play(cls.alice, cls.mixed, fixture_type=FixtureType.Friendly)
        # Last season: Carl 3 x M1
        for _ in range(3):
            cls.play(cls.carl, cls.m1, season=cls.other_season)

    @classmethod
    def play(cls, member, team, season=None, fixture_type=FixtureType.League):
        season = season or cls.season
        match = Match.objects.create(our_team=team, opp_team=cls.opp, fixture_type=fixture_type,
                                     date=season.start + timedelta(days=1), season=season)
        Appearance.objects.create(member=member, match=match)


def summary(rows):
    """ Simplifies get_participation results to (name, {team: apps}, total) tuples. """
    return [(r['member'].full_name(), {t.short_name: n for t, n in r['teams']}, r['total'])
            for r in rows]


class GetParticipationTests(ParticipationTestData):

    def test_counts_per_member_and_team_for_a_season(self):
        self.assertEqual(summary(get_participation(season=self.season)), [
            ('Bob Baker', {'M1': 2, 'M2': 1, 'Mixed': 1}, 4),
            ('Alice Able', {'L1': 1, 'Mixed': 1}, 2),
            ('Charlie Cole', {'M2': 1}, 1),
        ])

    def test_teams_are_in_position_order(self):
        bob = get_participation(season=self.season)[0]
        self.assertEqual([t.short_name for t, _ in bob['teams']], ['M1', 'M2', 'Mixed'])

    def test_no_season_means_all_seasons(self):
        self.assertEqual(summary(get_participation()), [
            ('Bob Baker', {'M1': 2, 'M2': 1, 'Mixed': 1}, 4),
            ('Charlie Cole', {'M1': 3, 'M2': 1}, 4),
            ('Alice Able', {'L1': 1, 'Mixed': 1}, 2),
        ])

    def test_gender_filters_on_the_member(self):
        # Alice's Mixed appearance is included, as she is the member filtered on
        self.assertEqual(summary(get_participation(season=self.season, gender=Gender.Female)), [
            ('Alice Able', {'L1': 1, 'Mixed': 1}, 2),
        ])

    def test_fixture_type(self):
        self.assertEqual(
            summary(get_participation(season=self.season, fixture_type=FixtureType.Cup)),
            [('Bob Baker', {'M1': 1}, 1)])


PARTICIPATION_QUERY = """
query ($season: String, $gender: String, $fixtureType: String) {
  memberParticipation(season: $season, gender: $gender, fixtureType: $fixtureType) {
    firstName lastName totalApps teams { shortName slug position appearances }
  }
}
"""


class MemberParticipationGraphQLTests(ParticipationTestData):

    def query(self, **variables):
        response = self.client.post('/graphql', json.dumps({
            'query': PARTICIPATION_QUERY, 'variables': variables,
        }), content_type='application/json')
        return response.json()

    def test_anonymous_user_gets_results(self):
        result = self.query(season='this-season', gender='Male', fixtureType='League')
        self.assertNotIn('errors', result)
        self.assertEqual(result['data']['memberParticipation'], [
            {'firstName': 'Bob', 'lastName': 'Baker', 'totalApps': 3, 'teams': [
                {'shortName': 'M1', 'slug': 'm1', 'position': 1, 'appearances': 1},
                {'shortName': 'M2', 'slug': 'm2', 'position': 2, 'appearances': 1},
                {'shortName': 'Mixed', 'slug': 'mixed', 'position': 51, 'appearances': 1},
            ]},
            {'firstName': 'Charlie', 'lastName': 'Cole', 'totalApps': 1, 'teams': [
                {'shortName': 'M2', 'slug': 'm2', 'position': 2, 'appearances': 1},
            ]},
        ])

    def test_all_seasons(self):
        result = self.query()
        self.assertEqual(sum(r['totalApps'] for r in result['data']['memberParticipation']), 10)

    def test_unknown_season(self):
        result = self.query(season='no-such-season')
        self.assertEqual(result['errors'][0]['message'], 'Unknown season "no-such-season".')


class MemberParticipationPageTests(ParticipationTestData):

    def test_anonymous_user_sees_page(self):
        self.assertEqual(reverse('member_participation'), '/members/participation/')
        response = self.client.get(reverse('member_participation'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, '<title>')
        self.assertContains(response, 'Member Participation')
        self.assertEqual(response.context['props'], {
            'currentSeason': 'this-season',
            'seasons': ['this-season', 'last-season'],
            'teams': [
                {'long_name': 'M1', 'short_name': 'M1', 'slug': 'm1', 'position': 1,
                 'gender': 'Mens', 'regular': True},
                {'long_name': 'M2', 'short_name': 'M2', 'slug': 'm2', 'position': 2,
                 'gender': 'Mens', 'regular': True},
                {'long_name': 'L1', 'short_name': 'L1', 'slug': 'l1', 'position': 21,
                 'gender': 'Ladies', 'regular': True},
                {'long_name': 'Mixed', 'short_name': 'Mixed', 'slug': 'mixed', 'position': 51,
                 'gender': 'Mixed', 'regular': False},
            ],
        })

    def test_staff_get_the_export_url(self):
        self.client.force_login(make_user('staff@example.com', is_staff=True))
        response = self.client.get(reverse('member_participation'))
        self.assertEqual(response.context['props']['exportUrl'],
                         reverse('member_participation_export'))

    def test_non_staff_do_not_get_the_export_url(self):
        self.assertNotIn('exportUrl', self.client.get(reverse('member_participation')).context['props'])
        self.client.force_login(make_user('member@example.com'))
        self.assertNotIn('exportUrl', self.client.get(reverse('member_participation')).context['props'])

    def test_nav_link_shown_to_anonymous_users(self):
        response = self.client.get(reverse('stats'))
        self.assertContains(
            response,
            'href="{}" class="nav-link">Member Participation</a>'.format(
                reverse('member_participation')))


def make_user(email, is_staff=False):
    return CshcUser.objects.create_user(email=email, password='pw', is_staff=is_staff,
                                        first_name='Test', last_name='User')


class MemberParticipationExportTests(ParticipationTestData):

    def export(self, **params):
        return self.client.get(reverse('member_participation_export'), params)

    def lines(self, response):
        # utf-8-sig drops the byte order mark at the start
        return response.content.decode('utf-8-sig').splitlines()

    def setUp(self):
        self.client.force_login(make_user('staff@example.com', is_staff=True))

    def test_anonymous_user_is_redirected_to_login(self):
        self.client.logout()
        response = self.export()
        self.assertEqual(response.status_code, 302)
        self.assertIn('login', response['Location'])

    def test_non_staff_user_is_forbidden(self):
        self.client.force_login(make_user('member@example.com'))
        self.assertEqual(self.export().status_code, 403)

    def test_defaults_to_current_season_league_matches(self):
        response = self.export()
        self.assertEqual(response['Content-Type'], 'text/csv; charset=utf-8')
        self.assertTrue(response.content.startswith(codecs.BOM_UTF8))
        self.assertEqual(response['Content-Disposition'],
                         'attachment; filename="member-participation-this-season.csv"')
        # Mixed is shown as Bob played a league match for it; members are listed by name
        self.assertEqual(self.lines(response), [
            'First Name,Last Name,Gender,M1,M2,L1,Mixed,Total',
            'Alice,Able,Female,0,0,1,0,1',
            'Bob,Baker,Male,1,1,0,1,3',
            'Charlie,Cole,Male,0,1,0,0,1',
        ])

    def test_all_seasons_fixture_types_and_gender(self):
        response = self.export(season='None', fixtureType='None', gender='Female')
        self.assertEqual(response['Content-Disposition'],
                         'attachment; filename="member-participation-all-seasons.csv"')
        self.assertEqual(self.lines(response), [
            'First Name,Last Name,Gender,L1,Mixed,Total',
            'Alice,Able,Female,1,1,2',
        ])

    def test_team_and_name_filters(self):
        # Mixed isn't shown: no listed member played a league match for it
        self.assertEqual(self.lines(self.export(team='m2', textSearch='char')), [
            'First Name,Last Name,Gender,M1,M2,L1,Total',
            'Charlie,Cole,Male,0,1,0,1',
        ])

    def test_accented_names(self):
        Member.objects.filter(pk=self.alice.pk).update(last_name='Lourenço')
        self.assertIn('Alice,Lourenço,Female,0,0,1,0,1', self.lines(self.export()))

    def test_unknown_season(self):
        self.assertEqual(self.export(season='no-such-season').status_code, 404)
