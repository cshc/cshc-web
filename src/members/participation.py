""" Member participation: the number of appearances each member has made for each team.

    Used by the public Member Participation stats page (via the memberParticipation GraphQL query)
    and its staff-only CSV export. Counts match those on a member's own playing record
    ('Team Representations').
"""

import csv

from django.db.models import Count

from core.models import Gender, TeamGender
from matches.eligibility import REGULAR_ORDINALS
from matches.models import Appearance, FixtureType
from teams.models import ClubTeam
from .models import Member


def get_participation(season=None, gender=None, fixture_type=None):
    """ Returns one dict per member with at least one appearance matching the filters.

        season:       a Season, or None for all seasons
        gender:       a member gender (e.g. 'Male'), or None for all members
        fixture_type: a match fixture type (e.g. 'League'), or None for all fixture types

        Each dict has the keys: member, teams (a list of (ClubTeam, appearances) tuples in team
        position order) and total. The list is sorted by total (most first), then name.
    """
    apps = Appearance.objects.all()
    if season is not None:
        apps = apps.filter(match__season=season)
    if gender:
        apps = apps.filter(member__gender=gender)
    if fixture_type:
        apps = apps.filter(match__fixture_type=fixture_type)

    # Clear the default Meta ordering, which would otherwise be added to the GROUP BY
    counts = list(
        apps.order_by()
        .values('member_id', 'match__our_team_id')
        .annotate(apps=Count('id'))
    )

    members = Member.objects.in_bulk({c['member_id'] for c in counts})
    teams = ClubTeam.objects.in_bulk({c['match__our_team_id'] for c in counts})

    by_member = {}
    for c in counts:
        by_member.setdefault(c['member_id'], []).append((teams[c['match__our_team_id']], c['apps']))

    rows = []
    for member_id, team_apps in by_member.items():
        team_apps.sort(key=lambda ta: ta[0].position)
        rows.append({
            'member': members[member_id],
            'teams': team_apps,
            'total': sum(n for _, n in team_apps),
        })

    rows.sort(key=lambda r: (-r['total'], r['member'].pref_first_name(), r['member'].last_name))
    return rows


# The team gender matching a member gender
TEAM_GENDER_FOR = {Gender.Male: TeamGender.Mens, Gender.Female: TeamGender.Ladies}


def column_teams(rows, gender=None, fixture_type=None):
    """ The teams to show as columns, in position order. The same rule as the page's table:
        - all active regular sides of the gender (both genders if None)
        - unless the fixture type is League, all other active teams of that gender, and Mixed teams
        - any other team that the members in rows have played for
    """
    team_gender = TEAM_GENDER_FOR.get(gender)
    league = fixture_type == FixtureType.League
    shown = {}
    for team in ClubTeam.objects.active():
        matches_gender = team_gender is None or team.gender == team_gender
        if team.ordinal in REGULAR_ORDINALS:
            include = matches_gender
        else:
            include = not league and (matches_gender or team.gender == TeamGender.Mixed)
        if include:
            shown[team.pk] = team
    for row in rows:
        for team, _ in row['teams']:
            shown.setdefault(team.pk, team)
    return sorted(shown.values(), key=lambda t: t.position)


def write_participation_csv(out, rows, teams):
    """ Writes rows (from get_participation) as CSV to out: a header and one line per member.
        Unlike the page's table, there is no Players total line, so the file is easy to sort and
        analyse.
    """
    writer = csv.writer(out)
    writer.writerow(['First Name', 'Last Name', 'Gender'] + [t.short_name for t in teams] + ['Total'])
    for row in rows:
        apps = {team.pk: n for team, n in row['teams']}
        writer.writerow([row['member'].pref_first_name(), row['member'].last_name,
                         row['member'].gender] +
                        [apps.get(t.pk, 0) for t in teams] + [row['total']])
