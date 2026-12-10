import React from 'react';
import PropTypes from 'prop-types';
import FilterableList from 'components/common/FilterableList';
import ParticipationFilterSet from './ParticipationFilterSet';
import ParticipationListWrapper from './ParticipationListWrapper';
import TeamPropType from './teamPropType';

const MemberParticipation = ({ currentSeason, seasons, teams }) => {
  const filterSet = (
    <ParticipationFilterSet currentSeason={currentSeason} seasons={seasons} teams={teams} />
  );
  const listWrapper = <ParticipationListWrapper currentSeason={currentSeason} teams={teams} />;
  // A narrower filter column than usual, to leave more room for the team columns
  return (
    <FilterableList
      filterSet={filterSet}
      listWrapper={listWrapper}
      filterSetClassName="col-lg-3"
      listWrapperClassName="col-lg-9"
    />
  );
};

MemberParticipation.propTypes = {
  currentSeason: PropTypes.string.isRequired,
  seasons: PropTypes.arrayOf(PropTypes.string).isRequired,
  teams: PropTypes.arrayOf(TeamPropType).isRequired,
};

export default MemberParticipation;
