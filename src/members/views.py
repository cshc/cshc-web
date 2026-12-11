"""
Views relating to CSHC Members
"""

import codecs
import logging
import copy
from django.http import Http404, HttpResponse
from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.core.exceptions import PermissionDenied
from django.views.generic import DetailView, TemplateView, View
from django.views.generic.edit import UpdateView
from django.urls import reverse, reverse_lazy
from django.conf import settings
from django.contrib import messages
from django.contrib.sites.models import Site
from templated_email import send_templated_mail
from core.models import CshcUser
from core.forms import UserProfileForm
from core.utils import get_thumbnail_url
from competitions.models import Season
from teams.models import ClubTeam
from matches.eligibility import REGULAR_ORDINALS, regular_teams
from matches.models import FixtureType
from .models import Member
from .participation import column_teams, get_participation, write_participation_csv
from .forms import MemberProfileForm

LOG = logging.getLogger(__name__)


def js_members():
    """
    Return a list of all members, with id and name properties,
    suitable for passing to JavaScript.
    """
    return [{'id': x.id, 'name': x.full_name()} for x in Member.objects.only('id', 'first_name', 'known_as', 'last_name')]


class MemberListView(TemplateView):
    """ View with a list of all members"""
    template_name = 'members/member_list.html'

    def get_context_data(self, **kwargs):
        context = super(MemberListView, self).get_context_data(**kwargs)

        current_season = Season.current()
        context['props'] = {
            'canViewMap': self.request.user.has_perm('members.view_personal_data'),
            'currentSeason': current_season.slug,
            'teams': list(ClubTeam.objects.active().values('long_name', 'slug')),
            'seasons': list(Season.objects.all().order_by('-slug').values_list('slug', flat=True)),
        }
        return context


class StaffRequiredMixin(UserPassesTestMixin):
    """ Restricts a view to staff. Anonymous users are redirected to log in; logged-in non-staff
        users get a 403.
    """

    def test_func(self):
        return self.request.user.is_staff

    def handle_no_permission(self):
        # Django 2.0 would otherwise send logged-in users back to the login page
        if self.request.user.is_authenticated:
            raise PermissionDenied
        return super(StaffRequiredMixin, self).handle_no_permission()


class MemberParticipationView(TemplateView):
    """ Public view of the number of appearances each member has made for each team """
    template_name = 'members/participation.html'

    def get_context_data(self, **kwargs):
        context = super(MemberParticipationView, self).get_context_data(**kwargs)
        context['props'] = {
            'currentSeason': Season.current().slug,
            'seasons': list(Season.objects.all().order_by('-slug').values_list('slug', flat=True)),
            # Used for the Team filter and to decide which team columns are always shown
            'teams': [{
                'long_name': t.long_name,
                'short_name': t.short_name,
                'slug': t.slug,
                'position': t.position,
                'gender': t.gender,
                'regular': t.ordinal in REGULAR_ORDINALS,
            } for t in ClubTeam.objects.active().order_by('position')],
        }
        if self.request.user.is_staff:
            context['props']['exportUrl'] = reverse('member_participation_export')
        return context


# The URL query value for 'All' on the Member Participation page (NoFilter in util/constants.js)
NO_FILTER = 'None'


class MemberParticipationExportView(StaffRequiredMixin, View):
    """ Staff-only CSV export of the Member Participation table.

        Takes the page's URL query parameters, so the export matches the filtered table: season
        (default the current season), gender, fixtureType (default League), team and textSearch.
        Members are listed by name.
    """

    def get(self, request):
        params = request.GET
        season_slug = params.get('season')
        if season_slug is None:
            season = Season.current()
        elif season_slug == NO_FILTER:
            season = None
        else:
            season = Season.objects.filter(slug=season_slug).first()
            if season is None:
                raise Http404('Unknown season "{}"'.format(season_slug))
        gender = params.get('gender')
        gender = None if gender in (None, NO_FILTER) else gender
        fixture_type = params.get('fixtureType', FixtureType.League)
        fixture_type = None if fixture_type == NO_FILTER else fixture_type

        rows = get_participation(season=season, gender=gender, fixture_type=fixture_type)
        team = params.get('team')
        if team:
            rows = [r for r in rows if any(t.slug == team for t, _ in r['teams'])]
        search = params.get('textSearch', '').strip().lower()
        if search:
            rows = [r for r in rows if search in '{} {}'.format(
                r['member'].pref_first_name(), r['member'].last_name).lower()]
        rows.sort(key=lambda r: (r['member'].pref_first_name().lower(),
                                 r['member'].last_name.lower()))

        response = HttpResponse(content_type='text/csv; charset=utf-8')
        # A byte order mark, so Excel reads the file as UTF-8 (accented names are otherwise garbled)
        response.write(codecs.BOM_UTF8)
        response['Content-Disposition'] = 'attachment; filename="member-participation-{}.csv"'.format(
            season.slug if season else 'all-seasons')
        write_participation_csv(response, rows, column_teams(rows, gender, fixture_type))
        return response


class EligibilityView(StaffRequiredMixin, TemplateView):
    """ Staff-only view of player eligibility for a team (see matches.eligibility). """
    template_name = 'members/eligibility.html'

    def get_context_data(self, **kwargs):
        context = super(EligibilityView, self).get_context_data(**kwargs)
        context['season'] = Season.current()
        context['props'] = {
            # Only active sides are offered in the team drop-downs
            'teams': list(regular_teams().filter(active=True).values(
                'short_name', 'long_name', 'gender')),
        }
        return context


def send_link_req(request):
    """ Send a player link request email to the website admin """
    try:
        send_templated_mail(
            from_email=settings.SERVER_EMAIL,
            recipient_list=[settings.SERVER_EMAIL],
            template_name='req_player_link',
            context={
                'user': request.user,
                'base_url': "https://" + Site.objects.get_current().domain,
                'members_admin_url': "{}?q={}".format(reverse('admin:members_member_changelist'), request.user.get_full_name())
            },
        )
    except:
        LOG.error("Failed to send player link request email for {}".format(
            request.user), exc_info=True, extra={'request': request})
        messages.error(
            request,
            "Sorry - we were unable to handle your request. Please try again later.")
        return False
    else:
        messages.success(
            request,
            "Thanks - your request to be linked to a player/club member has been sent to the website administrator.")
        return True


@login_required
def profile(request):
    link_req_cookie = 'link_req_sent-{}'.format(request.user.id)
    context = {}
    kwargs = dict(user=request.user)
    member = Member.objects.safe_get(**kwargs)
    context['member'] = member

    # We store the fact that the user has requested to be linked to a Member in a cookie
    # This way we don't show the link request again (on the same browser) once they've clicked on it
    try:
        context['link_req_sent'] = int(request.COOKIES.get(
            link_req_cookie, 0))
    except ValueError:
        context['link_req_sent'] = 0

    if request.method == 'POST':
        if request.POST.get('request_link') == '1':
            # This is a request to link the authenticated user to a member.
            context['form'] = UserProfileForm(instance=request.user)
            try:
                success = send_link_req(request)
                if success:
                    context['link_req_sent'] = 1
            except CshcUser.DoesNotExist:
                pass
        elif request.POST.get('no_member') == '1':
            # This is a User with no member associated. So we should use the UserProfileForm.
            form = UserProfileForm(request.POST, instance=request.user)
            if form.is_valid():
                updated_user = form.save()
                messages.success(
                    request,
                    "Your profile has been updated successfully")
                context['form'] = UserProfileForm(instance=updated_user)
            else:
                messages.error(
                    request,
                    "Profile could not be updated. See individual fields for details.")
                context['form'] = form
        else:
            # This is a User with an associated Member. Use the MemberProfileForm.
            form = MemberProfileForm(
                request.POST, request.FILES, instance=member)
            if form.is_valid():
                updated_member = form.save()
                messages.success(
                    request,
                    "Your profile has been updated successfully")
                context['form'] = MemberProfileForm(instance=updated_member)
                context['form'].fields['dob'].initial = updated_member.dob
            else:
                messages.error(
                    request,
                    "Profile could not be updated. See individual fields for details.")
                context['form'] = form

    else:
        # if req_link is supplied in the url params, trigger the player link request now
        req_link_id = request.GET.get('req_link_id')
        if not member and not context['link_req_sent'] and req_link_id is not None:
            try:
                success = send_link_req(request)
                if success:
                    context['link_req_sent'] = 1
            except CshcUser.DoesNotExist:
                pass

        # Create the appropriate form, populated with the model data
        context['form'] = MemberProfileForm(
            instance=member) if member is not None else UserProfileForm(instance=request.user)

    response = render(request, 'account/profile.html', context)
    response.set_cookie(link_req_cookie, context.get('link_req_sent', 0))
    return response


class MemberDetailView(DetailView):
    """ View of a particular member"""
    model = Member

    def get_context_data(self, **kwargs):
        context = super(MemberDetailView, self).get_context_data(**kwargs)
        member = context['member']

        current_squad = member.current_squad()
        squad = dict(slug=current_squad.team.slug,
                     name=current_squad.team.long_name) if current_squad is not None else None

        is_me = (self.request.user.is_authenticated and
                 self.request.user.has_member() and
                 self.request.user.member.id == member.id)

        context['props'] = dict(
            isMe=is_me,
            member=dict(
                id=member.id,
                firstName=member.pref_first_name(),
                lastName=member.last_name,
                profilePicUrl=get_thumbnail_url(
                    member.profile_pic, '255x255', 'center', member.profile_pic_cropping),
                prefPosition=member.get_pref_position_display(),
                squad=squad,
                isUmpire=member.is_umpire,
            ),
        )
        return context
