""" Member participation: the number of appearances each member has made for each team.

    Used by the public Member Participation stats page (via the memberParticipation GraphQL query).
    Counts match those on a member's own playing record ('Team Representations').
"""

from django.db.models import Count

from matches.models import Appearance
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
