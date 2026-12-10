""" URL routing for the Member views.
"""

from django.conf.urls import url
from . import views

urlpatterns = [

    # E.g. '/members/'                  - Lists all club members. Filterable.
    url(r'^$',
        views.MemberListView.as_view(),
        name="member_list"
        ),

    # E.g. '/members/participation/'    - Appearances per member per team. Filterable.
    url(r'^participation/$',
        views.MemberParticipationView.as_view(),
        name="member_participation"
        ),

    # E.g. '/members/eligibility/'      - Staff-only player eligibility for a team
    url(r'^eligibility/$',
        views.EligibilityView.as_view(),
        name="eligibility"
        ),

    # E.g. '/members/32/'               - Details of a particular member
    url(r'^(?P<pk>\d+)/.*$',            # Note the trailing '.*' is important as this URL uses react-router to manipulate the rest of this URL
        views.MemberDetailView.as_view(),
        name="member_detail"
        ),
]
