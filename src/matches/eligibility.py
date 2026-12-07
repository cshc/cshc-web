""" Team eligibility calculations.

    For a given club team and season, works out what percentage of each player's
    appearances were for that team or a lower side. A player who has played 50% or
    more of their matches for the team or a lower side is considered eligible.

    Only league match appearances for regular numbered sides (e.g. M1-M7 or L1-L7) of the
    same gender as the given team are counted. Friendlies, cup matches, and Vets, Indoor and
    Mixed appearances are ignored, as are fixtures that haven't been played yet.

    Used by the 'team_eligibility' management command and the Eligibility stats page.
"""

from django.db.models import Count, Min, Q
from django.utils import timezone

from members.models import Member
from teams.models import ClubTeam
from .models import Appearance, FixtureType

# The ordinals of the regular numbered sides (1sts, 2nds etc).
REGULAR_ORDINALS = ['T{}'.format(i) for i in range(1, 13)]


class EligibilityError(ValueError):
    """ Raised when eligibility can't be calculated for the given inputs. """


def regular_teams():
    """ Returns the club teams that eligibility can be calculated for, in position order. """
    return ClubTeam.objects.filter(ordinal__in=REGULAR_ORDINALS).order_by('position')


def get_regular_team(short_name):
    """ Returns the regular club team with the given short name (case-insensitive).

        Raises EligibilityError if there is no such team, or it isn't a regular numbered side.
    """
    try:
        team = ClubTeam.objects.get(short_name__iexact=short_name)
    except ClubTeam.DoesNotExist:
        raise EligibilityError('Unknown team "{}". Valid teams: {}'.format(
            short_name, ', '.join(regular_teams().values_list('short_name', flat=True))))

    if team.ordinal not in REGULAR_ORDINALS:
        raise EligibilityError('{} is not a regular numbered side.'.format(team.short_name))

    return team


def get_eligibility(team, season, min_team=None, max_team=None):
    """ Returns one dict per player who has played a league match for a regular side of the team's
        gender in the season, sorted by highest side played, then appearances (most first).

        If min_team is given, only players whose highest side is min_team or above are included.
        If max_team is given, only players whose highest side is max_team or below are included.

        Each dict has the keys: member, highest_team, total, team_apps (appearances for the
        team itself), team_or_lower, pct, eligible.
    """
    for other in (min_team, max_team):
        if other is not None and other.gender != team.gender:
            raise EligibilityError('{} and {} are not the same gender.'.format(
                team.short_name, other.short_name))

    stats = (
        Appearance.objects
        .filter(
            match__season=season,
            match__fixture_type=FixtureType.League,
            match__date__lte=timezone.now().date(),
            match__our_team__gender=team.gender,
            match__our_team__ordinal__in=REGULAR_ORDINALS,
        )
        # Clear the default Meta ordering, which would otherwise be added to the GROUP BY
        .order_by()
        .values('member_id')
        .annotate(
            total=Count('id'),
            team_apps=Count('id', filter=Q(match__our_team=team)),
            team_or_lower=Count('id', filter=Q(match__our_team__position__gte=team.position)),
            highest_pos=Min('match__our_team__position'),
        )
    )

    if min_team is not None:
        stats = stats.filter(highest_pos__lte=min_team.position)
    if max_team is not None:
        stats = stats.filter(highest_pos__gte=max_team.position)

    stats = list(stats)
    members = Member.objects.in_bulk([s['member_id'] for s in stats])
    teams_by_pos = {t.position: t for t in regular_teams().filter(gender=team.gender)}

    rows = [{
        'member': members[s['member_id']],
        'highest_team': teams_by_pos[s['highest_pos']],
        'total': s['total'],
        'team_apps': s['team_apps'],
        'team_or_lower': s['team_or_lower'],
        'pct': 100.0 * s['team_or_lower'] / s['total'],
        # Integer comparison avoids rounding issues at exactly 50%
        'eligible': 2 * s['team_or_lower'] >= s['total'],
    } for s in stats]

    rows.sort(key=lambda r: (r['highest_team'].position, -r['total'],
                             r['member'].last_name, r['member'].first_name))
    return rows
