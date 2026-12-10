import React from 'react';
import PropTypes from 'prop-types';

const FilterableList = ({ filterSet, listWrapper, filterSetClassName, listWrapperClassName }) => (
  <div className="row">
    <div className={`col-12 ${filterSetClassName}`}>{filterSet}</div>
    <div className={`col-12 ${listWrapperClassName}`}>{listWrapper}</div>
  </div>
);

FilterableList.propTypes = {
  filterSet: PropTypes.node.isRequired,
  listWrapper: PropTypes.node.isRequired,
  // Bootstrap column widths for larger screens (smaller screens stack the filters above the list)
  filterSetClassName: PropTypes.string,
  listWrapperClassName: PropTypes.string,
};

FilterableList.defaultProps = {
  filterSetClassName: 'col-lg-4',
  listWrapperClassName: 'col-lg-8',
};

export default FilterableList;
