export type AuthCallbackParams = {
  code?: string;
  accessToken?: string;
  refreshToken?: string;
  tokenHash?: string;
  type?: string;
  errorDescription?: string;
};

export function parseAuthCallbackParams(url: string): AuthCallbackParams {
  const [withoutHash, hashPart = ""] = url.split("#");
  const queryPart = withoutHash.includes("?")
    ? withoutHash.split("?")[1] ?? ""
    : "";

  const queryParams = new URLSearchParams(queryPart);
  const hashParams = new URLSearchParams(hashPart);

  return {
    code: queryParams.get("code") || hashParams.get("code") || undefined,
    accessToken:
      hashParams.get("access_token") ||
      queryParams.get("access_token") ||
      undefined,
    refreshToken:
      hashParams.get("refresh_token") ||
      queryParams.get("refresh_token") ||
      undefined,
    tokenHash:
      queryParams.get("token_hash") ||
      hashParams.get("token_hash") ||
      undefined,
    type:
      queryParams.get("type") ||
      hashParams.get("type") ||
      undefined,
    errorDescription:
      queryParams.get("error_description") ||
      hashParams.get("error_description") ||
      queryParams.get("error") ||
      hashParams.get("error") ||
      undefined,
  };
}
