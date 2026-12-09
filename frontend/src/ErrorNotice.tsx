interface Props {
  message: string
  onRetry?: () => void
}

function ErrorNotice({ message, onRetry }: Props) {
  return (
    <div className="error-box" role="alert">
      <p className="error">{message}</p>
      {onRetry && <button onClick={onRetry}>Try again</button>}
    </div>
  )
}

export default ErrorNotice