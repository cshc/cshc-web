/**
 * The Eligibility app (staff only) lists, for a chosen team, the percentage of each
 * player's league appearances this season that were for that team or a lower side.
 */
import 'util/monitoring';
import Eligibility from 'components/members/Eligibility';
import render from '../ReactRenderer';

render(Eligibility);

/* eslint-disable global-require */
// Hot Module Replacement API
if (module.hot) {
  module.hot.accept('../components/members/Eligibility', () => {
    const NewEligibility = require('../components/members/Eligibility').default;
    render(NewEligibility);
  });
}
/* eslint-enable global-require */
