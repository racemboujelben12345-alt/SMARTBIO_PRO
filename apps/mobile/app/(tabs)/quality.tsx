import { ScrollView, StyleSheet, Text, View } from "react-native";
import { BadgeCheck, ClipboardCheck, Fingerprint, ShieldAlert } from "lucide-react-native";
import { palette } from "../../src/theme/tokens";

const rows=[
  ["Patient-level separation","Defined in research pipeline","document"],
  ["Image provenance","Requires local metadata","pending"],
  ["ROI annotation review","Manual pilot; completion not assumed","pending"],
  ["Reference target provenance","Must be explicit per sample","document"],
];
export default function QualityScreen(){return <ScrollView style={s.page} contentContainerStyle={s.content}>
  <Text style={s.kicker}>TRUST & TRACEABILITY</Text><Text style={s.title}>Quality control</Text><Text style={s.copy}>Quality gates are presented as evidence states, not as clinical certification.</Text>
  <View style={s.banner}><ShieldAlert color={palette.amber} size={20}/><View style={{flex:1}}><Text style={s.bannerTitle}>Evidence review required</Text><Text style={s.bannerCopy}>This interface does not automatically certify image quality or measurement validity.</Text></View></View>
  {rows.map(([name,detail,state])=><View key={name} style={s.row}><View style={s.rowIcon}>{state==="document"?<ClipboardCheck color={palette.blue} size={18}/>:<Fingerprint color={palette.amber} size={18}/>}</View><View style={{flex:1}}><Text style={s.rowTitle}>{name}</Text><Text style={s.rowCopy}>{detail}</Text></View><Text style={[s.state,{color:state==="document"?palette.blue:palette.amber}]}>{state==="document"?"DEFINED":"PENDING"}</Text></View>)}
  <View style={s.footer}><BadgeCheck color={palette.teal} size={17}/><Text style={s.footerText}>A defined protocol is not the same as a completed validation result.</Text></View>
</ScrollView>}
const s=StyleSheet.create({page:{flex:1,backgroundColor:palette.background},content:{padding:24,gap:15},kicker:{color:palette.teal,fontSize:10,fontWeight:"800",letterSpacing:1.4,marginTop:12},title:{color:palette.text,fontSize:28,fontWeight:"900"},copy:{color:palette.muted,fontSize:13,lineHeight:20},banner:{flexDirection:"row",gap:12,padding:16,borderRadius:17,backgroundColor:"rgba(242,200,121,.07)",borderColor:"rgba(242,200,121,.18)",borderWidth:1},bannerTitle:{color:"#F1D49B",fontSize:12,fontWeight:"800"},bannerCopy:{color:palette.muted,fontSize:10,lineHeight:16,marginTop:5},row:{flexDirection:"row",alignItems:"center",gap:12,backgroundColor:palette.surface,padding:15,borderRadius:16,borderWidth:1,borderColor:palette.border},rowIcon:{width:34,height:34,borderRadius:11,backgroundColor:palette.surfaceRaised,alignItems:"center",justifyContent:"center"},rowTitle:{color:palette.text,fontSize:11,fontWeight:"800"},rowCopy:{color:palette.muted,fontSize:9,lineHeight:14,marginTop:4},state:{fontSize:8,fontWeight:"900",letterSpacing:.7},footer:{flexDirection:"row",gap:9,alignItems:"center",padding:14},footerText:{color:palette.muted,fontSize:10,flex:1,lineHeight:15}});
