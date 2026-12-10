import React from 'react';
import PropTypes from 'prop-types';
import { UrlQueryParamTypes, addUrlProps, pushUrlQuery } from 'react-url-query';
import { FilterName } from 'util/constants';
import { FilterGroup } from 'components/filters';
import { BooleanFilter, TextFilter, SelectFilter } from 'components/filters/UrlFilter';
import TeamPropType, { findTeam } from '../teamPropType';

export const urlPropsQueryConfig = {
  [FilterName.TextSearch]: {
    type: UrlQueryParamTypes.string,
  },
  [FilterName.Team]: {
    type: UrlQueryParamTypes.string,
  },
  [FilterName.MinTeam]: {
    type: UrlQueryParamTypes.string,
  },
  [FilterName.MaxTeam]: {
    type: UrlQueryParamTypes.string,
  },
  [FilterName.EligibleOnly]: {
    type: UrlQueryParamTypes.boolean,
  },
  [FilterName.WithTeamApps]: {
    type: UrlQueryParamTypes.boolean,
  },
};

const teamOption = team => ({ value: team.short_name, label: team.long_name });

const EligibilityFilterSet = ({ teams, team }) => {
  // The lowest/highest team filters only offer teams of the selected team's gender
  const selectedTeam = findTeam(teams, team);
  const rangeOptions = teams
    .filter(t => !selectedTeam || t.gender === selectedTeam.gender)
    .map(teamOption);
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
      <FilterGroup title="Team">
        <SelectFilter
          filterName={FilterName.Team}
          options={teams.map(teamOption)}
          urlQueryConfig={urlPropsQueryConfig[FilterName.Team]}
          placeholder="Choose a team..."
          stacked
        />
      </FilterGroup>
      <FilterGroup title="Only show...">
        <BooleanFilter
          filterName={FilterName.EligibleOnly}
          defaultValue
          urlQueryConfig={urlPropsQueryConfig[FilterName.EligibleOnly]}
          label="Eligible players"
        />
        <BooleanFilter
          filterName={FilterName.WithTeamApps}
          defaultValue
          urlQueryConfig={urlPropsQueryConfig[FilterName.WithTeamApps]}
          label="Players with team appearances"
        />
      </FilterGroup>
      <FilterGroup title="Highest Team">
        <SelectFilter
          filterName={FilterName.MaxTeam}
          label="Max"
          options={rangeOptions}
          urlQueryConfig={urlPropsQueryConfig[FilterName.MaxTeam]}
          placeholder="Any team"
          stacked
        />
        <SelectFilter
          filterName={FilterName.MinTeam}
          label="Min"
          options={rangeOptions}
          urlQueryConfig={urlPropsQueryConfig[FilterName.MinTeam]}
          placeholder="Any team"
          stacked
        />
      </FilterGroup>
    </div>
  );
};

EligibilityFilterSet.propTypes = {
  teams: PropTypes.arrayOf(TeamPropType).isRequired,
  team: PropTypes.string,
};

EligibilityFilterSet.defaultProps = {
  team: undefined,
};

// Wrapped so the lowest/highest team options can follow the selected team
export default addUrlProps({
  urlPropsQueryConfig: { [FilterName.Team]: urlPropsQueryConfig[FilterName.Team] },
})(EligibilityFilterSet);
