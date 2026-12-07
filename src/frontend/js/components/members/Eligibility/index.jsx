import React from 'react';
import PropTypes from 'prop-types';
import FilterableList from 'components/common/FilterableList';
import EligibilityFilterSet from './EligibilityFilterSet';
import EligibilityListWrapper from './EligibilityListWrapper';
import TeamPropType from './teamPropType';

const Eligibility = ({ teams }) => {
  const filterSet = <EligibilityFilterSet teams={teams} />;
  const listWrapper = <EligibilityListWrapper teams={teams} />;
  return <FilterableList filterSet={filterSet} listWrapper={listWrapper} />;
};

Eligibility.propTypes = {
  teams: PropTypes.arrayOf(TeamPropType).isRequired,
};

export default Eligibility;
