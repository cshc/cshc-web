import PropTypes from 'prop-types';

/** A regular club team, as passed to the Eligibility app in window.props.teams */
export default PropTypes.shape({
  short_name: PropTypes.string,
  long_name: PropTypes.string,
  gender: PropTypes.string,
});

/** Returns the team with the given short name (or undefined) */
export const findTeam = (teams, shortName) => teams.find(t => t.short_name === shortName);
