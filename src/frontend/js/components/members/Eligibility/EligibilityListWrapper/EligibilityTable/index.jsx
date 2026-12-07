import React from 'react';
import PropTypes from 'prop-types';
import UrlSyncedReactTable from 'components/common/UrlSyncedReactTable';
import commonStyles from 'components/common/style.scss';
import Urls from 'util/urls';
import styles from './style.scss';

const EligibilityTable = ({
  rows,
  team,
  page,
  pageSize,
  sorted,
  onChangePage,
  onChangeSorted,
  onChangeUrlQueryParams,
}) => (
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
        },
        {
          Header: 'Last Name',
          id: 'lastName',
          accessor: 'lastName',
          className: styles.name,
          headerClassName: `${styles.name} text-left`,
        },
        {
          Header: <abbr title="Highest side played for this season">Highest</abbr>,
          id: 'highest',
          // Sort by team position (M1 before M2 etc), but display the team name
          accessor: 'highestTeamPosition',
          Cell: row => row.original.highestTeam,
          className: 'text-center',
          width: 75,
        },
        {
          Header: <abbr title="Appearances for regular sides">Apps</abbr>,
          id: 'apps',
          accessor: 'totalApps',
          className: 'text-center',
          width: 60,
        },
        {
          Header: <abbr title={`Appearances for ${team} or a lower side`}>{team}-</abbr>,
          id: 'lowerApps',
          accessor: 'teamOrLowerApps',
          className: 'text-center',
          width: 60,
        },
        {
          Header: '%',
          id: 'percentage',
          accessor: 'percentage',
          Cell: row => Math.round(row.value),
          className: 'text-center',
          width: 60,
        },
        {
          Header: 'Eligible',
          id: 'eligible',
          accessor: 'eligible',
          Cell: row =>
            (row.value ? (
              <i className="fas fa-check g-color-green" title="Eligible" />
            ) : (
              <i className="fas fa-times g-color-red" title="Not eligible" />
            )),
          className: 'text-center',
          width: 70,
        },
      ]}
      data={rows}
      page={page}
      pageSize={pageSize}
      sorted={sorted}
      minRows={rows.length > 0 ? 0 : 5}
      onChangePage={onChangePage}
      onSortedChange={onChangeSorted}
      onChangeUrlQueryParams={onChangeUrlQueryParams}
      NoDataComponent={() => <div className="rt-noData">No players found</div>}
      getTdProps={(state, rowInfo) => ({
        onClick: () => {
          if (rowInfo) window.location = Urls.member_detail(rowInfo.original.memberId);
        },
        className: 'g-cursor-pointer',
        title: 'View member details',
      })}
    />
    <div className="g-py-20">
      {rows.length} players ({rows.filter(r => r.eligible).length} eligible)
    </div>
  </div>
);

EligibilityTable.propTypes = {
  rows: PropTypes.arrayOf(PropTypes.shape()).isRequired,
  team: PropTypes.string.isRequired,
  pageSize: PropTypes.number,
  page: PropTypes.number,
  sorted: PropTypes.arrayOf(PropTypes.shape()),
  onChangePage: PropTypes.func.isRequired,
  onChangeSorted: PropTypes.func.isRequired,
  onChangeUrlQueryParams: PropTypes.func.isRequired,
};

EligibilityTable.defaultProps = {
  pageSize: 20,
  page: 1,
  sorted: [],
};

export default EligibilityTable;
