import React from 'react';
import PropTypes from 'prop-types';
import Loading from 'components/common/Loading';
import EligibilityTable from './EligibilityTable';

const matchesName = (row, textSearch) => {
  const search = textSearch.toLowerCase();
  return `${row.firstName} ${row.lastName}`.toLowerCase().includes(search);
};

// Default order (when no column sort is chosen): percentage (lowest first), then
// highest team (M1 before M2 etc), then name (first name, then last name)
const defaultOrder = (a, b) =>
  a.percentage - b.percentage ||
  a.highestTeamPosition - b.highestTeamPosition ||
  a.firstName.localeCompare(b.firstName) ||
  a.lastName.localeCompare(b.lastName);

const EligibilityListWrapper = ({
  data,
  team,
  textSearch,
  eligibleOnly,
  withTeamApps,
  networkStatus,
  loading,
  ...props
}) => {
  if (!team) {
    return (
      <div className="g-py-20 text-center g-color-gray-dark-v4">
        Choose a team to see which players are eligible for it.
      </div>
    );
  }
  const isLoading = loading || networkStatus === 1 || networkStatus === 2 || networkStatus === 4;
  if (isLoading) return <Loading message="Loading eligibility..." />;

  const rows = (data || [])
    .filter(row => !eligibleOnly || row.eligible)
    // Players who have appeared at least once for the selected team
    .filter(row => !withTeamApps || row.teamApps > 0)
    .filter(row => !textSearch || matchesName(row, textSearch))
    .sort(defaultOrder);

  return <EligibilityTable rows={rows} team={team} {...props} />;
};

EligibilityListWrapper.propTypes = {
  data: PropTypes.arrayOf(PropTypes.shape()),
  team: PropTypes.string,
  textSearch: PropTypes.string,
  eligibleOnly: PropTypes.bool,
  withTeamApps: PropTypes.bool,
  networkStatus: PropTypes.number,
  loading: PropTypes.bool,
};

EligibilityListWrapper.defaultProps = {
  data: undefined,
  team: undefined,
  textSearch: undefined,
  // On by default; unticking the filter puts eligibleOnly=0 in the URL
  eligibleOnly: true,
  // On by default, like eligibleOnly
  withTeamApps: true,
  networkStatus: 7,
  loading: false,
};

export default EligibilityListWrapper;
