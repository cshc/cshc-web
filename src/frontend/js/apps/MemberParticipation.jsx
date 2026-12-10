/**
 * The Member Participation app lists the number of appearances each member has made for each team.
 */
import 'util/monitoring';
import MemberParticipation from 'components/members/MemberParticipation';
import render from '../ReactRenderer';

render(MemberParticipation);

/* eslint-disable global-require */
// Hot Module Replacement API
if (module.hot) {
  module.hot.accept('../components/members/MemberParticipation', () => {
    const NewMemberParticipation = require('../components/members/MemberParticipation').default;
    render(NewMemberParticipation);
  });
}
/* eslint-enable global-require */
