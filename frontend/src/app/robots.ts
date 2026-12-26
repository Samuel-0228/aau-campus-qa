import type { MetadataRoute } from "next";

export default function robots(): MetadataRoute.Robots {
  return {
    rules: {
      userAgent: "*",
      allow: ["/", "/questions", "/notices", "/hub", "/experiences", "/resources", "/deadlines", "/planner"],
      disallow: ["/admin/", "/api/", "/settings", "/profile", "/notifications", "/forms/verify/"],
    },
  };
}
