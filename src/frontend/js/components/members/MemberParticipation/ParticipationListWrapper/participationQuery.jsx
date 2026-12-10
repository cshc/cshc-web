import gql from 'graphql-tag';
import { compose, graphql } from 'react-apollo';
import withApolloResults from 'components/common/ApolloResults';
import { FixtureType, NoFilter } from 'util/constants';

export const PARTICIPATION_QUERY = gql`
  query MemberParticipation($season: String, $gender: String, $fixtureType: String) {
    memberParticipation(season: $season, gender: $gender, fixtureType: $fixtureType) {
      memberId
      firstName
      lastName
      totalApps
      teams {
        shortName
        slug
        position
        appearances
      }
    }
  }
`;

const filterValue = value => (value && value !== NoFilter ? value : undefined);

export const participationOptions = {
  options: ({ currentSeason, season, gender, fixtureType }) => ({
    variables: {
      // No season/fixture type in the URL means the defaults (current season, League);
      // 'All' (NoFilter) means no filter
      season: season === undefined ? currentSeason : filterValue(season),
      gender: filterValue(gender),
      fixtureType: fixtureType === undefined ? FixtureType.League : filterValue(fixtureType),
    },
    fetchPolicy: 'cache-and-network',
  }),
  props: ({ data, ...props }) => ({
    networkStatus: data.networkStatus,
    loading: data.loading,
    error: data.error,
    data: data.memberParticipation,
    loadingMessage: 'Loading member participation...',
    ...props,
  }),
};

export default compose(graphql(PARTICIPATION_QUERY, participationOptions), withApolloResults);
