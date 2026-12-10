import type { NextFunction, Request, Response } from "express";
import { createRemoteJWKSet, decodeProtectedHeader, jwtVerify } from "jose";

export type AuthenticatedUser = {
  id: string;
  email: string | null;
  role: string;
  provider: string | null;
};

declare global {
  namespace Express {
    interface Request {
      user?: AuthenticatedUser;
    }
  }
}

export type AuthMiddlewareOptions = {
  supabaseUrl?: string;
  supabaseJwksUrl?: string;
  supabaseJwtSecret?: string;
};

function extractBearerToken(headerValue: string | undefined): string | null {
  if (!headerValue) return null;
  const match = /^Bearer\s+(.+)$/i.exec(headerValue.trim());
  return match?.[1]?.trim() || null;
}

export function isAuthConfigured(options: AuthMiddlewareOptions): boolean {
  return Boolean(options.supabaseUrl && (options.supabaseJwksUrl || options.supabaseJwtSecret));
}

export function createAuthMiddleware(options: AuthMiddlewareOptions) {
  const jwks = options.supabaseJwksUrl
    ? createRemoteJWKSet(new URL(options.supabaseJwksUrl))
    : null;
  const secretKey = options.supabaseJwtSecret
    ? new TextEncoder().encode(options.supabaseJwtSecret)
    : null;
  const expectedIssuer = options.supabaseUrl
    ? `${options.supabaseUrl}/auth/v1`
    : undefined;

  return async function requireAuth(
    req: Request,
    res: Response,
    next: NextFunction,
  ): Promise<void> {
    if (!options.supabaseUrl || (!jwks && !secretKey)) {
      res.status(503).json({
        error: "API authentication verification is not configured on the server.",
        code: "AUTH_NOT_CONFIGURED",
      });
      return;
    }

    const token = extractBearerToken(req.headers.authorization);
    if (!token) {
      res.status(401).json({
        error: "Authentication required. Please sign in and retry.",
        code: "AUTH_REQUIRED",
      });
      return;
    }

    try {
      const header = decodeProtectedHeader(token);
      const verifyOptions = {
        audience: "authenticated",
        ...(expectedIssuer ? { issuer: expectedIssuer } : {}),
      };

      let payload;
      if (header.alg?.startsWith("HS")) {
        if (!secretKey) {
          throw new Error("HS256 token received but SUPABASE_JWT_SECRET is not configured.");
        }
        ({ payload } = await jwtVerify(token, secretKey, verifyOptions));
      } else if (jwks) {
        ({ payload } = await jwtVerify(token, jwks, verifyOptions));
      } else if (secretKey) {
        ({ payload } = await jwtVerify(token, secretKey, verifyOptions));
      } else {
        throw new Error("No verification key available.");
      }

      if (typeof payload.sub !== "string" || payload.sub.length === 0) {
        res.status(401).json({
          error: "Invalid session token subject.",
          code: "INVALID_TOKEN",
        });
        return;
      }

      const appMetadata =
        payload.app_metadata && typeof payload.app_metadata === "object"
          ? (payload.app_metadata as Record<string, unknown>)
          : undefined;

      req.user = {
        id: payload.sub,
        email: typeof payload.email === "string" ? payload.email : null,
        role: typeof payload.role === "string" ? payload.role : "authenticated",
        provider:
          typeof appMetadata?.provider === "string" ? appMetadata.provider : null,
      };

      next();
    } catch {
      res.status(401).json({
        error: "Invalid or expired session token. Please sign in again.",
        code: "INVALID_TOKEN",
      });
    }
  };
}
