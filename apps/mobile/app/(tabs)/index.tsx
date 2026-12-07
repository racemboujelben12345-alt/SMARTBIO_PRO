import { useEffect, useState } from "react";
import type { ReactNode } from "react";
import { useRouter } from "expo-router";
import { Pressable, ScrollView, StyleSheet, Text, View, useWindowDimensions } from "react-native";
import type { StyleProp, ViewStyle } from "react-native";
import { LinearGradient } from "expo-linear-gradient";
import { Activity, ArrowUpRight, Beaker, Camera, ChevronRight, CircleDot, FlaskConical, ShieldCheck, Sparkles } from "lucide-react-native";
import { getResearchOverview, ResearchOverview } from "../../src/lib/api";
import { palette, radii } from "../../src/theme/tokens";

function Panel({ children, style }: { children: ReactNode; style?: StyleProp<ViewStyle> }) {
  return <View style={[styles.panel, style]}>{children}</View>;
}
function Eyebrow({ children }: { children: ReactNode }) {
  return <Text style={styles.eyebrow}>{children}</Text>;
}

export default function HomeScreen() {
  const { width } = useWindowDimensions();
  const router = useRouter();
  const [overview, setOverview] = useState<ResearchOverview | null>(null);
  const [apiState, setApiState] = useState<"loading" | "online" | "offline">("loading");
  useEffect(() => {
    let active = true;
    getResearchOverview().then((data) => { if (active) { setOverview(data); setApiState("online"); } })
      .catch(() => { if (active) setApiState("offline"); });
    return () => { active = false; };
  }, []);
  const wide = width >= 760;

  return (
    <ScrollView style={styles.page} contentContainerStyle={[styles.content, wide && styles.contentWide]}>
      <View style={styles.topbar}>
        <View style={styles.brandRow}>
          <LinearGradient colors={["#54E0CB", "#288DAD"]} style={styles.brandMark}><Activity color="#06202B" size={23} strokeWidth={2.7} /></LinearGradient>
          <View><Text style={styles.brand}>SMARTBIO</Text><Text style={styles.brandSub}>OPTICAL BIOMARKER RESEARCH</Text></View>
        </View>
        <View style={styles.avatar}><Text style={styles.avatarText}>SB</Text></View>
      </View>

      <LinearGradient colors={["#12394A", "#102B40", "#17243B"]} start={{x:0,y:0}} end={{x:1,y:1}} style={styles.hero}>
        <View style={styles.heroGlow} />
        <View style={styles.heroTop}><View style={styles.livePill}><CircleDot color={palette.teal} size={9} /><Text style={styles.liveText}>RESEARCH WORKSPACE</Text></View><Sparkles color="#8DEBDD" size={20} /></View>
        <Text style={styles.heroTitle}>Better signals.{"\n"}More reliable science.</Text>
        <Text style={styles.heroCopy}>A quality-aware research environment for smartphone-based optical biomarker exploration.</Text>
        <View style={styles.heroFoot}><View><Eyebrow>PROJECT SCOPE</Eyebrow><Text style={styles.heroFootValue}>Hb  ·  Bilirubin</Text></View><View style={styles.heroFootDivider} /><View><Eyebrow>MODE</Eyebrow><Text style={styles.heroFootValue}>Non-diagnostic</Text></View></View>
      </LinearGradient>

      <View style={styles.sectionHeader}><View><Eyebrow>YOUR WORKSPACE</Eyebrow><Text style={styles.sectionTitle}>Research overview</Text></View><View style={styles.statusChip}><View style={[styles.statusDot, {backgroundColor: apiState === "online" ? palette.teal : apiState === "offline" ? palette.amber : palette.blue}]} /><Text style={styles.statusText}>{apiState === "online" ? "API CONNECTED" : apiState === "offline" ? "API OFFLINE" : "CONNECTING"}</Text></View></View>

      <View style={[styles.metricGrid, wide && styles.metricGridWide]}>
        <Panel style={styles.metricCard}><View style={styles.metricIcon}><Beaker color={palette.teal} size={19} /></View><Text style={styles.metricLabel}>BIOMARKERS</Text><Text style={styles.metricValue}>02</Text><Text style={styles.metricHint}>Separate research branches</Text></Panel>
        <Panel style={styles.metricCard}><View style={styles.metricIcon}><ShieldCheck color={palette.blue} size={19} /></View><Text style={styles.metricLabel}>QUALITY GATES</Text><Text style={styles.metricValue}>—</Text><Text style={styles.metricHint}>Awaiting local evidence</Text></Panel>
        <Panel style={styles.metricCard}><View style={styles.metricIcon}><FlaskConical color={palette.violet} size={19} /></View><Text style={styles.metricLabel}>LOCAL ARTIFACTS</Text><Text style={styles.metricValue}>{overview ? String(overview.artifactCount).padStart(2,"0") : "—"}</Text><Text style={styles.metricHint}>{overview?.message || "Connect the research API"}</Text></Panel>
      </View>

      <View style={styles.sectionHeader}><View><Eyebrow>QUICK ACCESS</Eyebrow><Text style={styles.sectionTitle}>Explore SMARTBIO</Text></View></View>
      <View style={[styles.quickGrid, wide && styles.quickGridWide]}>
        <Pressable accessibilityRole="button" onPress={() => router.push("/(tabs)/capture")} style={({pressed}) => [styles.panel, styles.quickCard, pressed && styles.quickPressed]}><View style={[styles.quickIcon,{backgroundColor:"rgba(72,214,194,.12)"}]}><Camera color={palette.teal} size={20}/></View><Text style={styles.quickTitle}>Image capture</Text><Text style={styles.quickCopy}>Prepare an acquisition and review its quality metadata.</Text><ChevronRight color={palette.muted} size={18} /></Pressable>
        <Pressable accessibilityRole="button" onPress={() => router.push("/(tabs)/research")} style={({pressed}) => [styles.panel, styles.quickCard, pressed && styles.quickPressed]}><View style={[styles.quickIcon,{backgroundColor:"rgba(181,162,255,.12)"}]}><FlaskConical color={palette.violet} size={20}/></View><Text style={styles.quickTitle}>Experiments</Text><Text style={styles.quickCopy}>Inspect available reports and reproducibility evidence.</Text><ChevronRight color={palette.muted} size={18} /></Pressable>
      </View>

      <Panel style={styles.notice}>
        <View style={styles.noticeIcon}><ShieldCheck color={palette.amber} size={19}/></View>
        <View style={{flex:1}}><Text style={styles.noticeTitle}>Research prototype · Not for diagnosis</Text><Text style={styles.noticeCopy}>No clinical result is generated by this interface. Estimates remain experimental until independently validated against appropriate reference measurements.</Text></View>
        <ArrowUpRight color={palette.muted} size={17}/>
      </Panel>
      <Text style={styles.footer}>SMARTBIO PRO  ·  RESEARCH SOFTWARE  ·  V1.0</Text>
    </ScrollView>
  );
}
const styles = StyleSheet.create({
  page:{flex:1,backgroundColor:palette.background}, content:{paddingHorizontal:20,paddingTop:22,paddingBottom:34,gap:22,maxWidth:980,width:"100%",alignSelf:"center"}, contentWide:{paddingHorizontal:36,paddingTop:34},
  topbar:{flexDirection:"row",alignItems:"center",justifyContent:"space-between"},brandRow:{flexDirection:"row",alignItems:"center",gap:11},brandMark:{width:42,height:42,borderRadius:14,alignItems:"center",justifyContent:"center"},brand:{color:palette.text,fontSize:17,fontWeight:"900",letterSpacing:2},brandSub:{color:palette.muted,fontSize:8,fontWeight:"700",letterSpacing:1.35,marginTop:3},avatar:{width:38,height:38,borderRadius:14,backgroundColor:palette.surfaceRaised,borderWidth:1,borderColor:palette.border,alignItems:"center",justifyContent:"center"},avatarText:{color:palette.teal,fontWeight:"800",fontSize:11},
  hero:{borderRadius:28,padding:23,overflow:"hidden",gap:16,minHeight:240},heroGlow:{position:"absolute",right:-75,top:-105,width:250,height:250,borderRadius:150,backgroundColor:"rgba(72,214,194,.09)"},heroTop:{flexDirection:"row",alignItems:"center",justifyContent:"space-between"},livePill:{flexDirection:"row",alignItems:"center",gap:7,backgroundColor:"rgba(5,18,29,.35)",paddingHorizontal:11,paddingVertical:7,borderRadius:30},liveText:{color:"#A9EDE4",fontSize:9,fontWeight:"800",letterSpacing:1.1},heroTitle:{color:"#F3FBFC",fontSize:32,lineHeight:37,fontWeight:"800",letterSpacing:-.8},heroCopy:{color:"#B4CED8",fontSize:13,lineHeight:20,maxWidth:460},heroFoot:{flexDirection:"row",alignItems:"center",gap:22,marginTop:3},heroFootDivider:{width:1,height:30,backgroundColor:"rgba(255,255,255,.17)"},eyebrow:{color:palette.muted,fontSize:9,fontWeight:"800",letterSpacing:1.4},heroFootValue:{color:palette.text,fontSize:12,fontWeight:"700",marginTop:5},
  sectionHeader:{flexDirection:"row",alignItems:"flex-end",justifyContent:"space-between",gap:12},sectionTitle:{color:palette.text,fontSize:20,fontWeight:"800",letterSpacing:-.35,marginTop:5},statusChip:{flexDirection:"row",alignItems:"center",gap:7,backgroundColor:palette.surface,paddingHorizontal:10,paddingVertical:7,borderRadius:30,borderWidth:1,borderColor:palette.border},statusDot:{width:6,height:6,borderRadius:4},statusText:{color:palette.muted,fontSize:8,fontWeight:"800",letterSpacing:.7},
  metricGrid:{flexDirection:"row",flexWrap:"wrap",gap:10},metricGridWide:{gap:14},panel:{backgroundColor:palette.surface,borderWidth:1,borderColor:palette.border,borderRadius:radii.panel,padding:16},metricCard:{flexGrow:1,flexBasis:"30%",minWidth:145,gap:8},metricIcon:{width:34,height:34,borderRadius:11,backgroundColor:"rgba(255,255,255,.045)",alignItems:"center",justifyContent:"center"},metricLabel:{color:palette.muted,fontSize:8,fontWeight:"800",letterSpacing:1.1,marginTop:5},metricValue:{color:palette.text,fontSize:26,fontWeight:"800"},metricHint:{color:"#78909F",fontSize:10,lineHeight:15},
  quickGrid:{flexDirection:"row",flexWrap:"wrap",gap:10},quickGridWide:{gap:14},quickCard:{flexGrow:1,flexBasis:"45%",minWidth:145,gap:9},quickPressed:{opacity:0.78,transform:[{scale:0.985}]},quickIcon:{width:38,height:38,borderRadius:13,alignItems:"center",justifyContent:"center"},quickTitle:{color:palette.text,fontSize:14,fontWeight:"800"},quickCopy:{color:palette.muted,fontSize:11,lineHeight:17,minHeight:36},
  notice:{flexDirection:"row",alignItems:"flex-start",gap:11,backgroundColor:"rgba(242,200,121,.055)",borderColor:"rgba(242,200,121,.16)"},noticeIcon:{width:32,height:32,borderRadius:10,backgroundColor:"rgba(242,200,121,.1)",alignItems:"center",justifyContent:"center"},noticeTitle:{color:"#F1D49B",fontSize:11,fontWeight:"800",marginBottom:5},noticeCopy:{color:"#A7A7A0",fontSize:10,lineHeight:16},footer:{color:"#5E7584",fontSize:8,fontWeight:"700",letterSpacing:1.3,textAlign:"center",marginTop:1}
});
