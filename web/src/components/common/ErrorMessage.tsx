export const ErrorMessage: React.FC<{ message: string }> = ({ message }) =>
  message ? (
    <div
      role="alert"
      className="whitespace-pre-line rounded-lg border border-red-300 bg-red-50 p-3 text-sm text-red-800"
    >
      <strong>Error: </strong>
      {message}
    </div>
  ) : null
