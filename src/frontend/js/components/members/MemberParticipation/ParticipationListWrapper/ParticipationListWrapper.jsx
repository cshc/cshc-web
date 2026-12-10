import React from 'react';
import PropTypes from 'prop-types';
import Loading from 'components/common/Loading';
import ParticipationTable from './ParticipationTable';

const matchesName = (row, textSearch) => {
  const search = textSearch.toLowerCase();
  return `${row.firstName} ${row.lastName}`.toLowerCase().includes(search);
};

// Default order (when no column sort is chosen): first name, then last name
const byName = (a, b) =>
  a.firstName.localeCompare(b.firstName) || a.lastName.localeCompare(b.lastName);

const ParticipationListWrapper = ({
  data,
  textSearch,
  team,
  networkStatus,
  loading,
  ...props
}) => {
  const isLoading = loading || networkStatus === 1 || networkStatus === 2 || networkStatus === 4;
  if (isLoading) return <Loading message="Loading member participation..." />;

  const rows = (data || [])
    .filter(row => !textSearch || matchesName(row, textSearch))
    // Members who have played for the selected team (all their teams are still shown)
    .filter(row => !team || row.teams.some(t => t.slug === team))
    .sort(byName);

  return <ParticipationTable rows={rows} {...props} />;
};

ParticipationListWrapper.propTypes = {
  data: PropTypes.arrayOf(PropTypes.shape()),
  textSearch: PropTypes.string,
  team: PropTypes.string,
  networkStatus: PropTypes.number,
  loading: PropTypes.bool,
};

ParticipationListWrapper.defaultProps = {
  data: undefined,
  textSearch: undefined,
  team: undefined,
  networkStatus: 7,
  loading: false,
};

export default ParticipationListWrapper;
