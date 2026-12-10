import React from 'react';
import PropTypes from 'prop-types';
import keys from 'lodash/keys';
import { UrlQueryParamTypes, pushUrlQuery } from 'react-url-query';
import { FilterName, FixtureType, NoFilter } from 'util/constants';
import { FilterGroup } from 'components/filters';
import { TextFilter, SelectFilter } from 'components/filters/UrlFilter';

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

const ParticipationFilterSet = ({ currentSeason, seasons, teams }) => {
  const teamOptions = teams.map(team => ({ value: team.slug, label: team.long_name }));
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
  teams: PropTypes.arrayOf(
    PropTypes.shape({
      slug: PropTypes.string,
      long_name: PropTypes.string,
    }),
  ).isRequired,
};

export default ParticipationFilterSet;
