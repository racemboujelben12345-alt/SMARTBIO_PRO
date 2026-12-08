import { Redirect } from "expo-router";
import { useAuth } from "../src/context/AuthContext";

export default function Index() {
  const { session } = useAuth();
  return <Redirect href={session ? "/(tabs)" : "/auth"} />;
}
