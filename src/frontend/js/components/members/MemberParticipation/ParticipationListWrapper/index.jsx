import { compose } from 'react-apollo';
import { addUrlProps } from 'react-url-query';
import Paged from 'components/common/Paged';
import ParticipationQuery from './participationQuery';
import ParticipationListWrapper from './ParticipationListWrapper';
import { urlPropsQueryConfig } from '../ParticipationFilterSet';

// Custom URL param type for sorting (as used by the Member Playing Records list)
const SortUrlParam = {
  encode: (sorted) => {
    if (!sorted || sorted.length === 0) return undefined;
    const sort = sorted[0]; // Only support single column sort
    return sort.desc ? `-${sort.id}` : sort.id;
  },
  decode: (sortString) => {
    if (!sortString) return [];
    const desc = sortString.startsWith('-');
    const id = desc ? sortString.substring(1) : sortString;
    return [{ id, desc }];
  },
};

const withUrlProps = addUrlProps({
  urlPropsQueryConfig: {
    ...urlPropsQueryConfig,
    ...Paged,
    sorted: {
      type: SortUrlParam,
      queryParam: 'sort',
    },
  },
});

export default compose(withUrlProps, ParticipationQuery)(ParticipationListWrapper);
