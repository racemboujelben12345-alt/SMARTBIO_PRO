import type { ReactNode } from "react";
import {
  KeyboardAvoidingView,
  Platform,
  RefreshControl,
  ScrollView,
  StyleSheet,
  useWindowDimensions,
  View,
} from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";
import { palette } from "../theme/tokens";

type ScreenShellProps = {
  children: ReactNode;
  refreshing?: boolean;
  onRefresh?: () => void;
  keyboardAware?: boolean;
  maxWidth?: number;
};

export function ScreenShell({
  children,
  refreshing = false,
  onRefresh,
  keyboardAware = false,
  maxWidth = 820,
}: ScreenShellProps) {
  const { width } = useWindowDimensions();
  const wide = width >= 760;

  const scroll = (
    <ScrollView
      style={styles.scroll}
      contentContainerStyle={[styles.content, wide && styles.contentWide]}
      keyboardShouldPersistTaps="handled"
      refreshControl={
        onRefresh ? (
          <RefreshControl
            refreshing={refreshing}
            onRefresh={onRefresh}
            tintColor={palette.teal}
            colors={[palette.teal]}
          />
        ) : undefined
      }
    >
      <View style={[styles.inner, { maxWidth }]}>{children}</View>
    </ScrollView>
  );

  return (
    <SafeAreaView style={styles.safe} edges={["top", "left", "right"]}>
      {keyboardAware ? (
        <KeyboardAvoidingView
          style={styles.flex}
          behavior={Platform.OS === "ios" ? "padding" : undefined}
        >
          {scroll}
        </KeyboardAvoidingView>
      ) : (
        scroll
      )}
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  safe: {
    flex: 1,
    backgroundColor: palette.background,
  },
  flex: {
    flex: 1,
  },
  scroll: {
    flex: 1,
    backgroundColor: palette.background,
  },
  content: {
    paddingHorizontal: 20,
    paddingTop: 20,
    paddingBottom: 44,
    alignItems: "center",
  },
  contentWide: {
    paddingHorizontal: 36,
    paddingTop: 32,
  },
  inner: {
    width: "100%",
    gap: 22,
  },
});
