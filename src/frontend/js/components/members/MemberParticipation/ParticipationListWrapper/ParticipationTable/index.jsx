import React from 'react';
import PropTypes from 'prop-types';
import sortBy from 'lodash/sortBy';
import uniqBy from 'lodash/uniqBy';
import UrlSyncedReactTable from 'components/common/UrlSyncedReactTable';
import commonStyles from 'components/common/style.scss';
import { nonZero } from 'util/cshc';
import { DefaultPageSizeOptions } from 'util/constants';
import Urls from 'util/urls';
import styles from './style.scss';

// Every team played for by the given members, in team position order (M1, M2 ... Vets, Mixed)
const allTeams = rows =>
  sortBy(uniqBy([].concat(...rows.map(row => row.teams)), 'slug'), 'position');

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
  page,
  pageSize,
  sorted,
  onChangePage,
  onChangeSorted,
  onChangeUrlQueryParams,
}) => {
  const teams = allTeams(rows);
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
          ...teams.map(team => ({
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
      <div className="g-py-20">{rows.length} members</div>
    </div>
  );
};

ParticipationTable.propTypes = {
  rows: PropTypes.arrayOf(PropTypes.shape()).isRequired,
  pageSize: PropTypes.number,
  page: PropTypes.number,
  sorted: PropTypes.arrayOf(PropTypes.shape()),
  onChangePage: PropTypes.func.isRequired,
  onChangeSorted: PropTypes.func.isRequired,
  onChangeUrlQueryParams: PropTypes.func.isRequired,
};

ParticipationTable.defaultProps = {
  pageSize: 20,
  page: 1,
  sorted: [],
};

export default ParticipationTable;
