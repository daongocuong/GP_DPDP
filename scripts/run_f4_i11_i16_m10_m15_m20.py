"""Run the three F4 mixed-mutation rates on I11-I16."""

import run_f4_i1_i10_m10_m15_m20 as campaign


if __name__ == "__main__":
    campaign.INSTANCES = range(11, 17)
    campaign.OUTPUT = campaign.TEMPLATE.with_name(
        "F4-DepthMatchedCross-MixedMut-D2-4_I11-I16_M10-M15-M20_r01"
    )
    campaign.EXTRA_RESULT_SOURCES = (
        (campaign.TEMPLATE.with_name("F4-DepthMatchedCross-MixedMut-D2-4_I11-I16_M10_r01"), None),
    )
    campaign.main()
