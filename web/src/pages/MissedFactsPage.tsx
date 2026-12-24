import React from 'react'
import { api } from '../api/client'
import { PageHeading } from '../components/common/PageHeading'
import { ErrorMessage } from '../components/common/ErrorMessage'
import { Layout } from '../components/common/Layout'
import { useResource } from '../hooks/useResource'

const words = (name: string) => name.replace(/_/g, ' ').toLowerCase()

export const MissedFactsPage: React.FC = () => {
  const { data, error, isLoading } = useResource(api.missedFacts)

  return (
    <Layout>
      <div className="space-y-4">
        <PageHeading className="text-2xl font-bold">Missed facts</PageHeading>
        <p>
          What receivers of your handoffs answered wrongly on the first try, by kind of fact.
          Receivers are not named. This shows recall of selected facts, not understanding.
        </p>
        <ErrorMessage message={error} />
        {!data && isLoading && <p>Loading...</p>}
        {data && data.by_kind.length === 0 && <p>No answered checks yet.</p>}
        {data && data.by_kind.length > 0 && (
          <div className="overflow-x-auto rounded-lg bg-white p-4 shadow">
            <table className="w-full text-left">
              <caption className="mb-2 text-left">Checks taken: {data.total_checks}</caption>
              <thead>
                <tr className="border-b">
                  <th scope="col" className="py-2 pr-4">
                    Kind of fact
                  </th>
                  <th scope="col" className="py-2 pr-4">
                    Part asked about
                  </th>
                  <th scope="col" className="py-2 pr-4">
                    Times asked
                  </th>
                  <th scope="col" className="py-2">
                    Times missed
                  </th>
                </tr>
              </thead>
              <tbody>
                {data.by_kind.map((row) => (
                  <tr key={`${row.kind}|${row.field}`} className="border-b">
                    <th scope="row" className="py-2 pr-4 font-medium">
                      {words(row.kind)}
                    </th>
                    <td className="py-2 pr-4">{words(row.field)}</td>
                    <td className="py-2 pr-4">{row.asked}</td>
                    <td className="py-2">{row.missed}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </Layout>
  )
}
