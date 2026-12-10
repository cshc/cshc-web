import PropTypes from 'prop-types';

// An active club team, as passed to the page by MemberParticipationView
export default PropTypes.shape({
  long_name: PropTypes.string,
  short_name: PropTypes.string,
  slug: PropTypes.string,
  position: PropTypes.number,
  gender: PropTypes.string,
  // True for the regular numbered sides (M1, M2 ... L1, L2 ...)
  regular: PropTypes.bool,
});
