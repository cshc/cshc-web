import React from 'react';
import PropTypes from 'prop-types';
import FilterableList from 'components/common/FilterableList';
import ParticipationFilterSet from './ParticipationFilterSet';
import ParticipationListWrapper from './ParticipationListWrapper';

const MemberParticipation = ({ currentSeason, seasons, teams }) => {
  const filterSet = (
    <ParticipationFilterSet currentSeason={currentSeason} seasons={seasons} teams={teams} />
  );
  const listWrapper = <ParticipationListWrapper currentSeason={currentSeason} />;
  return <FilterableList filterSet={filterSet} listWrapper={listWrapper} />;
};

MemberParticipation.propTypes = {
  currentSeason: PropTypes.string.isRequired,
  seasons: PropTypes.arrayOf(PropTypes.string).isRequired,
  teams: PropTypes.arrayOf(
    PropTypes.shape({
      slug: PropTypes.string,
      long_name: PropTypes.string,
    }),
  ).isRequired,
};

export default MemberParticipation;
