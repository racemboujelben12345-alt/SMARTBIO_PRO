import { useEffect, useState } from "react";
import { ActivityIndicator, Pressable, ScrollView, StyleSheet, Text, View } from "react-native";
import { FileSearch, FlaskConical, RefreshCw } from "lucide-react-native";
import { getResearchOverview, ResearchOverview } from "../../src/lib/api";
import { palette } from "../../src/theme/tokens";

export default function ResearchScreen() {
  const [data,setData]=useState<ResearchOverview|null>(null); const [loading,setLoading]=useState(true); const [error,setError]=useState(false);
  const load=()=>{setLoading(true);setError(false);getResearchOverview().then(setData).catch(()=>setError(true)).finally(()=>setLoading(false));};
  useEffect(()=>{load();},[]);
  return <ScrollView style={s.page} contentContainerStyle={s.content}>
    <Text style={s.kicker}>EVIDENCE & EXPERIMENTS</Text><Text style={s.title}>Research observatory</Text><Text style={s.copy}>A transparent view of local experiment artifacts. No synthetic benchmark values are displayed.</Text>
    <View style={s.card}><View style={s.icon}><FlaskConical color={palette.violet} size={22}/></View><Text style={s.label}>LOCAL RESEARCH ARTIFACTS</Text><Text style={s.value}>{loading?"…":data?.artifactCount??"—"}</Text><Text style={s.muted}>{data?.message || (error?"Research API is not reachable.":"Checking local evidence source…")}</Text>
      {loading?<ActivityIndicator color={palette.teal} style={{marginTop:12}}/>:<Pressable accessibilityRole="button" onPress={load} style={s.refresh}><RefreshCw color={palette.teal} size={14}/><Text style={s.refreshText}>Refresh evidence inventory</Text></Pressable>}
    </View>
    <View style={s.empty}><FileSearch color={palette.muted} size={30}/><Text style={s.emptyTitle}>{error?"API connection unavailable":"No experiment preview loaded"}</Text><Text style={s.muted}>Connect the local Node.js API to the repository's outputs/local directory. Reports will appear here only when real files are detected.</Text></View>
    <Text style={s.note}>Scientific status: research prototype. Model performance and clinical validity are not asserted by this application.</Text>
  </ScrollView>;
}
const s=StyleSheet.create({page:{flex:1,backgroundColor:palette.background},content:{padding:24,gap:15},kicker:{color:palette.teal,fontSize:10,fontWeight:"800",letterSpacing:1.4,marginTop:12},title:{color:palette.text,fontSize:28,fontWeight:"900"},copy:{color:palette.muted,fontSize:13,lineHeight:20},card:{backgroundColor:palette.surface,borderColor:palette.border,borderWidth:1,borderRadius:22,padding:20,gap:9},icon:{width:42,height:42,borderRadius:14,backgroundColor:"rgba(181,162,255,.1)",alignItems:"center",justifyContent:"center"},label:{color:palette.muted,fontSize:9,fontWeight:"800",letterSpacing:1.1,marginTop:8},value:{color:palette.text,fontSize:35,fontWeight:"900"},muted:{color:palette.muted,fontSize:11,lineHeight:17},refresh:{flexDirection:"row",alignItems:"center",gap:8,marginTop:10,paddingVertical:6},refreshText:{color:palette.teal,fontSize:11,fontWeight:"800"},empty:{minHeight:190,alignItems:"center",justifyContent:"center",padding:22,gap:12,borderWidth:1,borderColor:palette.border,borderStyle:"dashed",borderRadius:22},emptyTitle:{color:palette.text,fontSize:14,fontWeight:"800"},note:{color:"#A99C7B",fontSize:10,lineHeight:16}});
