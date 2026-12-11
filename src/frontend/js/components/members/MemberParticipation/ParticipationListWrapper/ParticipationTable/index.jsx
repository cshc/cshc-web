import React from 'react';
import PropTypes from 'prop-types';
import sortBy from 'lodash/sortBy';
import uniqBy from 'lodash/uniqBy';
import UrlSyncedReactTable from 'components/common/UrlSyncedReactTable';
import commonStyles from 'components/common/style.scss';
import { nonZero } from 'util/cshc';
import { DefaultPageSizeOptions, FixtureType, NoFilter } from 'util/constants';
import Urls from 'util/urls';
import TeamPropType from '../../teamPropType';
import styles from './style.scss';

// The team gender matching a member gender filter value
const TeamGenderFor = { Male: 'Mens', Female: 'Ladies' };

/**
 * The team columns to show, in team position order (M1, M2 ... Vets, Mixed, Indoor):
 * - all regular sides of the selected gender (both genders if none is selected)
 * - unless the fixture type is League, all Vets, Mixed and Indoor teams of that gender
 *   (Mixed teams are shown for either gender)
 * - any other team that the listed members have played for
 */
const columnTeams = (teams, rows, gender, fixtureType) => {
  const teamGender = TeamGenderFor[gender];
  const league = fixtureType === undefined || fixtureType === FixtureType.League;
  const matchesGender = t => !teamGender || t.gender === teamGender;
  const shown = teams
    .filter(t => (t.regular
      ? matchesGender(t)
      : !league && (matchesGender(t) || t.gender === 'Mixed')))
    .map(t => ({ slug: t.slug, shortName: t.short_name, position: t.position }));
  const played = [].concat(...rows.map(row => row.teams));
  return sortBy(uniqBy(shown.concat(played), 'slug'), 'position');
};

const teamApps = (row, slug) => {
  const team = row.teams.find(t => t.slug === slug);
  return team ? team.appearances : 0;
};

// Larger page sizes than usual, so a whole season's squad fits on one page
const pageSizeOptions = [...DefaultPageSizeOptions, 150, 200];

// Footers count players across all the filtered members, not just the current page
const playersFooter = value => <strong>{nonZero(value)}</strong>;

const ParticipationTable = ({
  rows,
  teams,
  gender,
  fixtureType,
  exportUrl,
  page,
  pageSize,
  sorted,
  onChangePage,
  onChangeSorted,
  onChangeUrlQueryParams,
}) => {
  const genderFilter = gender === NoFilter ? undefined : gender;
  const shownTeams = columnTeams(teams, rows, genderFilter, fixtureType);
  return (
    <div className={commonStyles.reactTable}>
      <UrlSyncedReactTable
        className="-highlight"
        columns={[
          {
            Header: 'First Name',
            id: 'firstName',
            accessor: 'firstName',
            className: styles.name,
            headerClassName: `${styles.name} text-left`,
            Footer: <strong>Players</strong>,
          },
          {
            Header: 'Last Name',
            id: 'lastName',
            accessor: 'lastName',
            className: styles.name,
            headerClassName: `${styles.name} text-left`,
          },
          ...shownTeams.map(team => ({
            Header: team.shortName,
            id: team.slug,
            accessor: row => teamApps(row, team.slug),
            Cell: row => nonZero(row.value),
            // Most appearances first when a team column is clicked
            defaultSortDesc: true,
            className: 'text-center',
            headerClassName: 'text-center',
            footerClassName: 'text-center',
            // The number of players who have played for this team
            Footer: () => playersFooter(rows.filter(row => teamApps(row, team.slug) > 0).length),
            minWidth: 55,
          })),
          {
            Header: 'Total',
            id: 'total',
            accessor: 'totalApps',
            defaultSortDesc: true,
            className: 'text-center g-font-weight-600',
            headerClassName: 'text-center',
            footerClassName: 'text-center',
            Footer: () => playersFooter(rows.length),
            minWidth: 60,
          },
        ]}
        data={rows}
        page={page}
        pageSize={pageSize}
        pageSizeOptions={pageSizeOptions}
        sorted={sorted}
        minRows={rows.length > 0 ? 0 : 5}
        onChangePage={onChangePage}
        onSortedChange={onChangeSorted}
        onChangeUrlQueryParams={onChangeUrlQueryParams}
        NoDataComponent={() => <div className="rt-noData">No members found</div>}
        getTdProps={(state, rowInfo) => ({
          onClick: () => {
            if (rowInfo) window.location = Urls.member_detail(rowInfo.original.memberId);
          },
          className: 'g-cursor-pointer',
          title: 'View member details',
        })}
      />
      <div className="g-py-20 d-flex justify-content-between align-items-center">
        <span>{rows.length} members</span>
        {exportUrl && (
          // The export takes the page's URL query, so it matches the filtered table
          <a
            className="btn u-btn-outline-primary"
            href={`${exportUrl}${window.location.search}`}
            title="Download the filtered table as a CSV file"
          >
            <i className="fas fa-download g-mr-5" />
            Export CSV
          </a>
        )}
      </div>
    </div>
  );
};

ParticipationTable.propTypes = {
  rows: PropTypes.arrayOf(PropTypes.shape()).isRequired,
  teams: PropTypes.arrayOf(TeamPropType).isRequired,
  gender: PropTypes.string,
  fixtureType: PropTypes.string,
  // Only provided for staff
  exportUrl: PropTypes.string,
  pageSize: PropTypes.number,
  page: PropTypes.number,
  sorted: PropTypes.arrayOf(PropTypes.shape()),
  onChangePage: PropTypes.func.isRequired,
  onChangeSorted: PropTypes.func.isRequired,
  onChangeUrlQueryParams: PropTypes.func.isRequired,
};

ParticipationTable.defaultProps = {
  gender: undefined,
  // No fixture type in the URL means the default, League (see participationQuery)
  fixtureType: undefined,
  exportUrl: undefined,
  pageSize: 20,
  page: 1,
  sorted: [],
};

export default ParticipationTable;
