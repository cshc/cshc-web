import gql from 'graphql-tag';
import { compose, graphql } from 'react-apollo';
import withApolloResults from 'components/common/ApolloResults';
import { findTeam } from '../teamPropType';

export const ELIGIBILITY_QUERY = gql`
  query Eligibility($team: String!, $minTeam: String, $maxTeam: String) {
    eligibility(team: $team, minTeam: $minTeam, maxTeam: $maxTeam) {
      memberId
      firstName
      lastName
      highestTeam
      highestTeamPosition
      totalApps
      teamApps
      teamOrLowerApps
      percentage
      eligible
    }
  }
`;

export const eligibilityOptions = {
  // Nothing to fetch until a team has been chosen
  skip: ({ team }) => !team,
  options: ({ teams, team, minTeam, maxTeam }) => {
    // Ignore a lowest/highest team left over from a team of the other gender
    const selected = findTeam(teams, team);
    const sameGender = (shortName) => {
      const other = findTeam(teams, shortName);
      return selected && other && other.gender === selected.gender ? shortName : undefined;
    };
    return {
      variables: {
        team,
        minTeam: sameGender(minTeam),
        maxTeam: sameGender(maxTeam),
      },
      fetchPolicy: 'cache-and-network',
    };
  },
  props: ({ data, ...props }) => ({
    networkStatus: data.networkStatus,
    loading: data.loading,
    error: data.error,
    data: data.eligibility,
    loadingMessage: 'Loading eligibility...',
    ...props,
  }),
};

export default compose(graphql(ELIGIBILITY_QUERY, eligibilityOptions), withApolloResults);
