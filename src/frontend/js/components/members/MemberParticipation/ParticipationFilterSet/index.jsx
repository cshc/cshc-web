import React from 'react';
import PropTypes from 'prop-types';
import keys from 'lodash/keys';
import { UrlQueryParamTypes, addUrlProps, pushUrlQuery } from 'react-url-query';
import { FilterName, FixtureType, NoFilter } from 'util/constants';
import { FilterGroup } from 'components/filters';
import { TextFilter, SelectFilter } from 'components/filters/UrlFilter';
import TeamPropType from '../teamPropType';

export const urlPropsQueryConfig = {
  [FilterName.TextSearch]: {
    type: UrlQueryParamTypes.string,
  },
  [FilterName.Gender]: {
    type: UrlQueryParamTypes.string,
  },
  [FilterName.Season]: {
    type: UrlQueryParamTypes.string,
  },
  [FilterName.FixtureType]: {
    type: UrlQueryParamTypes.string,
  },
  [FilterName.Team]: {
    type: UrlQueryParamTypes.string,
  },
};

const genderOptions = [{ value: 'Male', label: 'Men' }, { value: 'Female', label: 'Ladies' }];

const fixtureTypeOptions = [{ value: NoFilter, label: 'All' }].concat(
  keys(FixtureType).map(ft => ({ value: ft, label: ft })),
);

// The team gender matching a member gender filter value
const TeamGenderFor = { Male: 'Mens', Female: 'Ladies' };

/**
 * The teams to offer: those of the selected gender, plus Mixed teams (all teams if no gender is
 * selected). The selected team is always kept, so the drop-down still shows it after the gender
 * is changed.
 */
const teamOptionsFor = (teams, gender, team) => {
  const teamGender = TeamGenderFor[gender];
  return teams
    .filter(t => !teamGender || t.gender === teamGender || t.gender === 'Mixed' || t.slug === team)
    .map(t => ({ value: t.slug, label: t.long_name }));
};

const ParticipationFilterSet = ({ currentSeason, seasons, teams, gender, team }) => {
  const teamOptions = teamOptionsFor(teams, gender, team);
  // The current season is the default; 'All' covers every season
  const seasonOptions = [{ value: NoFilter, label: 'All' }].concat(
    seasons.map(season => ({ value: season, label: season })),
  );
  return (
    <div>
      <div className="text-right">
        <button
          className="btn btn-link"
          onClick={() => {
            pushUrlQuery({});
          }}
        >
          Clear all
        </button>
      </div>
      <TextFilter
        filterName={FilterName.TextSearch}
        urlQueryConfig={urlPropsQueryConfig[FilterName.TextSearch]}
      />
      <FilterGroup title="Gender">
        <SelectFilter
          filterName={FilterName.Gender}
          options={genderOptions}
          urlQueryConfig={urlPropsQueryConfig[FilterName.Gender]}
          stacked
        />
      </FilterGroup>
      <FilterGroup title="Season">
        <SelectFilter
          filterName={FilterName.Season}
          options={seasonOptions}
          defaultValue={currentSeason}
          urlQueryConfig={urlPropsQueryConfig[FilterName.Season]}
          stacked
        />
      </FilterGroup>
      <FilterGroup title="Team">
        <SelectFilter
          filterName={FilterName.Team}
          options={teamOptions}
          urlQueryConfig={urlPropsQueryConfig[FilterName.Team]}
          placeholder="Any team"
          stacked
        />
      </FilterGroup>
      <FilterGroup title="Fixture Type">
        <SelectFilter
          filterName={FilterName.FixtureType}
          options={fixtureTypeOptions}
          defaultValue={FixtureType.League}
          urlQueryConfig={urlPropsQueryConfig[FilterName.FixtureType]}
          stacked
        />
      </FilterGroup>
    </div>
  );
};

ParticipationFilterSet.propTypes = {
  currentSeason: PropTypes.string.isRequired,
  seasons: PropTypes.arrayOf(PropTypes.string).isRequired,
  teams: PropTypes.arrayOf(TeamPropType).isRequired,
  gender: PropTypes.string,
  team: PropTypes.string,
};

ParticipationFilterSet.defaultProps = {
  gender: undefined,
  team: undefined,
};

// Wrapped so the team options can follow the selected gender
export default addUrlProps({
  urlPropsQueryConfig: {
    [FilterName.Gender]: urlPropsQueryConfig[FilterName.Gender],
    [FilterName.Team]: urlPropsQueryConfig[FilterName.Team],
  },
})(ParticipationFilterSet);
